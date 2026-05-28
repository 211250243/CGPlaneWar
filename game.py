"""game.py — 游戏状态机与核心控制流模块

本模块封装了"飞机大战"的全部游戏逻辑，包括：
  - 状态机管理（欢迎 / 游戏中 / 结束）
  - 实体生命周期管理（生成、更新、删除）
  - AABB 碰撞检测
  - Cohen-Sutherland 边界裁剪
  - 星空背景动画
  - HUD 绘制（血条 + 七段数码管得分）
  - 粒子爆炸特效

所有游戏状态封装在 Game 类中，零全局变量。
"""

import math
import random
from typing import List, Optional, Tuple

import pygame

from entities import Bullet, Enemy, Particle, Player, create_explosion
from graphics import (
    draw_bitmap_text,
    draw_circle,
    draw_health_bar,
    draw_line,
    draw_star_field,
    fill_polygon,
    is_outside_screen,
    put_pixel,
)


class Game:
    """飞机大战游戏主控制器。

    封装所有游戏状态和逻辑，实现完整的状态机循环。

    状态流转：
        WELCOME → (按回车) → PLAYING → (玩家死亡) → GAME_OVER → (按回车) → PLAYING

    Attributes:
        screen: Pygame 窗口表面（双缓冲）
        screen_width: 窗口宽度
        screen_height: 窗口高度
        state: 当前状态 ('welcome', 'playing', 'game_over')
        clock: Pygame 帧率时钟
        player: 玩家飞机实例（仅在 playing 时有效）
        enemies: 敌机列表
        bullets: 子弹列表
        particles: 爆炸粒子列表
        stars: 星空点数组
        score: 当前得分
        enemy_spawn_timer: 敌机生成计时器
        keys_pressed: 当前按下的键状态字典
        final_score: 游戏结束时显示的最终得分
    """

    # 游戏常量
    _SCREEN_WIDTH = 800
    _SCREEN_HEIGHT = 600
    _FPS = 60
    _ENEMY_SPAWN_INTERVAL = 1.2      # 敌机生成间隔（秒）
    _ENEMY_SPAWN_INTERVAL_MIN = 0.4  # 最小生成间隔
    _DIFFICULTY_SCALE = 0.98         # 每次生成后间隔缩放因子
    _NUM_STARS = 120                  # 星空星星数量

    def __init__(self, screen: pygame.Surface):
        """初始化游戏实例。

        Args:
            screen: Pygame 显示表面
        """
        self.screen = screen
        self.screen_width = self._SCREEN_WIDTH
        self.screen_height = self._SCREEN_HEIGHT
        self.state = 'welcome'
        self.clock = pygame.time.Clock()

        # 游戏实体（延迟初始化）
        self.player: Optional[Player] = None
        self.enemies: List[Enemy] = []
        self.bullets: List[Bullet] = []
        self.particles: List[Particle] = []

        # 星空背景
        self.stars: List[dict] = self._init_stars()

        # 游戏数据
        self.score = 0
        self.final_score = 0
        self.enemy_spawn_timer = 0.0
        self.enemy_spawn_interval = self._ENEMY_SPAWN_INTERVAL

    # ──────────────────────────────────────────
    #  星空初始化
    # ──────────────────────────────────────────

    def _init_stars(self) -> List[dict]:
        """初始化星空背景的星星数组。

        每颗星星有随机 x 坐标、y 坐标、亮度和下落速度，
        产生远近层次感的视差效果。

        Returns:
            星星字典列表
        """
        stars: List[dict] = []
        for _ in range(self._NUM_STARS):
            star = {
                'x': random.randint(0, self.screen_width - 1),
                'y': random.uniform(0, self.screen_height),
                'speed': random.uniform(0.3, 2.0),
                'brightness': random.randint(60, 200),
            }
            stars.append(star)
        return stars

    # ──────────────────────────────────────────
    #  游戏重置
    # ──────────────────────────────────────────

    def _reset_game(self) -> None:
        """重置游戏状态（开始新游戏时调用）。

        重新创建玩家飞机，清空敌机、子弹和粒子列表，重置得分和难度。
        """
        self.player = Player(
            self.screen_width / 2 - 25,
            self.screen_height - 80
        )
        self.enemies.clear()
        self.bullets.clear()
        self.particles.clear()
        self.score = 0
        self.enemy_spawn_timer = 0.0
        self.enemy_spawn_interval = self._ENEMY_SPAWN_INTERVAL

    # ──────────────────────────────────────────
    #  事件处理
    # ──────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理 Pygame 事件。

        根据当前状态分发事件：
          - welcome/game_over: 检测回车键切换状态
          - playing: 空格键发射子弹（单发）

        连续移动通过 pygame.key.get_pressed() 在 update() 中处理。

        Args:
            event: Pygame 事件对象
        """
        if event.type == pygame.QUIT:
            self.state = 'quit'

        elif event.type == pygame.KEYDOWN:
            # ESC 键：在欢迎界面和结束界面退出游戏
            if event.key == pygame.K_ESCAPE:
                if self.state in ('welcome', 'game_over'):
                    self.state = 'quit'

            if self.state == 'welcome':
                if event.key == pygame.K_RETURN:
                    self.state = 'playing'
                    self._reset_game()

            elif self.state == 'game_over':
                if event.key == pygame.K_RETURN:
                    self.state = 'playing'
                    self._reset_game()

            elif self.state == 'playing':
                if event.key == pygame.K_SPACE:
                    self._player_shoot()

    # ──────────────────────────────────────────
    #  玩家射击
    # ──────────────────────────────────────────

    def _player_shoot(self) -> None:
        """让玩家飞机发射子弹。"""
        if self.player is None:
            return
        new_bullets = self.player.shoot()
        self.bullets.extend(new_bullets)

    # ──────────────────────────────────────────
    #  敌机生成
    # ──────────────────────────────────────────

    def _spawn_enemy(self) -> None:
        """在屏幕顶部的随机 x 位置生成一架敌机。

        敌机初始 y 坐标在屏幕上方（负值），向下移动进入画面。
        生成后缩短生成间隔（难度递增）。
        """
        x = random.uniform(10, self.screen_width - 60)
        # 敌机完全在屏幕上方生成（y < -height），避免刚生成就与飞弹碰撞
        y = random.uniform(-90, -60)
        vy = random.uniform(120.0, 220.0)
        enemy = Enemy(x, y, vy)
        self.enemies.append(enemy)

        # 难度递增：缩短生成间隔
        self.enemy_spawn_interval = max(
            self._ENEMY_SPAWN_INTERVAL_MIN,
            self.enemy_spawn_interval * self._DIFFICULTY_SCALE
        )

    # ──────────────────────────────────────────
    #  爆炸特效
    # ──────────────────────────────────────────

    def _spawn_explosion(self, x: float, y: float) -> None:
        """在指定坐标生成爆炸粒子特效。

        Args:
            x: 爆炸中心 x
            y: 爆炸中心 y
        """
        particles = create_explosion(x, y, num_particles=12)
        self.particles.extend(particles)

    # ──────────────────────────────────────────
    #  AABB 碰撞检测
    # ──────────────────────────────────────────

    @staticmethod
    def aabb_overlap(
        a: Tuple[float, float, float, float],
        b: Tuple[float, float, float, float]
    ) -> bool:
        """检测两个 AABB（轴对齐包围盒）是否重叠。

        AABB 碰撞检测原理：
          两个矩形在 x 轴和 y 轴上的投影必须同时重叠。
          若任一轴上投影不重叠，则矩形不相交。

        条件（两矩形在 x 轴重叠）：
          max(a_min_x, b_min_x) < min(a_max_x, b_max_x)
        y 轴同理。

        Args:
            a: 矩形 A 的 (min_x, min_y, max_x, max_y)
            b: 矩形 B 的 (min_x, min_y, max_x, max_y)

        Returns:
            True 表示两个包围盒重叠（碰撞发生）
        """
        a_min_x, a_min_y, a_max_x, a_max_y = a
        b_min_x, b_min_y, b_max_x, b_max_y = b

        # x 轴投影重叠检测
        if a_max_x < b_min_x or b_max_x < a_min_x:
            return False
        # y 轴投影重叠检测
        if a_max_y < b_min_y or b_max_y < a_min_y:
            return False
        return True

    # ──────────────────────────────────────────
    #  碰撞检测主逻辑
    # ──────────────────────────────────────────

    def _check_collisions(self) -> None:
        """执行所有碰撞检测。

        检测类型：
          1. 子弹 vs 敌机：子弹击中敌机 → 双方消失 + 爆炸 + 加分
          2. 玩家 vs 敌机：敌机撞击玩家 → 敌机消失 + 爆炸 + 玩家扣血
        """
        if self.player is None:
            return

        player_aabb = self.player.get_aabb()

        # ── 子弹 vs 敌机 ──
        for bullet in self.bullets:
            if not bullet.active:
                continue
            bullet_aabb = bullet.get_aabb()
            for enemy in self.enemies:
                if not enemy.active:
                    continue
                # 跳过大部分还在屏幕上方之外的敌机（顶部超出屏幕 > 15px 时跳过）
                if enemy.y < -15:
                    continue
                enemy_aabb = enemy.get_aabb()
                if self.aabb_overlap(bullet_aabb, enemy_aabb):
                    # 碰撞发生
                    bullet.active = False
                    enemy.active = False
                    self.score += 10
                    # 在敌机位置生成爆炸
                    self._spawn_explosion(
                        enemy.x + enemy.width / 2,
                        enemy.y + enemy.height / 2
                    )
                    break  # 一颗子弹只能击中一架敌机

        # ── 玩家 vs 敌机 ──
        for enemy in self.enemies:
            if not enemy.active:
                continue
            if self.player is None:
                break
            enemy_aabb = enemy.get_aabb()
            if self.aabb_overlap(player_aabb, enemy_aabb):
                enemy.active = False
                self.player.health -= 1
                self._spawn_explosion(
                    enemy.x + enemy.width / 2,
                    enemy.y + enemy.height / 2
                )
                # 玩家死亡检测
                if self.player.health <= 0:
                    self._on_player_death()
                    break  # 玩家已死亡，立即停止碰撞检测

    # ──────────────────────────────────────────
    #  玩家死亡
    # ──────────────────────────────────────────

    def _on_player_death(self) -> None:
        """玩家死亡处理。

        在玩家位置生成大型爆炸特效，保存最终得分，切换到游戏结束状态。
        """
        if self.player is None:
            return
        self._spawn_explosion(
            self.player.x + self.player.width / 2,
            self.player.y + self.player.height / 2
        )
        # 大型爆炸（更多粒子）
        big_explosion = create_explosion(
            self.player.x + self.player.width / 2,
            self.player.y + self.player.height / 2,
            num_particles=24
        )
        self.particles.extend(big_explosion)
        self.final_score = self.score
        self.player = None
        self.state = 'game_over'

    # ──────────────────────────────────────────
    #  边界裁剪（Cohen-Sutherland 应用）
    # ──────────────────────────────────────────

    def _cleanup_offscreen_entities(self) -> None:
        """清理超出屏幕范围的实体。

        使用 Cohen-Sutherland 的 is_outside_screen 函数判断
        实体包围盒是否完全在屏幕外，若是则标记为 inactive。

        对 inactive 的实体从列表中移除。
        """
        # 清理子弹
        active_bullets = []
        for bullet in self.bullets:
            if not bullet.active:
                continue
            # 检查是否完全超出屏幕
            if is_outside_screen(
                bullet.x - bullet.radius, bullet.y - bullet.radius,
                bullet.radius * 2, bullet.radius * 2,
                self.screen_width, self.screen_height
            ):
                bullet.active = False
            if bullet.active:
                active_bullets.append(bullet)
        self.bullets = active_bullets

        # 清理敌机（仅移除完全超出屏幕底部的敌机；从上方进入的保留）
        active_enemies = []
        for enemy in self.enemies:
            if not enemy.active:
                continue
            # 只检查是否完全穿过屏幕底部（y > screen_height），不检查上方
            if enemy.y > self.screen_height + 20:
                enemy.active = False
            if enemy.active:
                active_enemies.append(enemy)
        self.enemies = active_enemies

        # 清理过期粒子
        self.particles = [p for p in self.particles if p.active]

    # ──────────────────────────────────────────
    #  主更新循环
    # ──────────────────────────────────────────

    def update(self, dt: float) -> None:
        """更新游戏逻辑（每帧调用）。

        仅在 'playing' 状态下执行更新。
        处理键盘输入、实体更新、敌机生成、碰撞检测和清理。

        Args:
            dt: 从上一帧到当前帧的时间步长（秒）
        """
        if self.state != 'playing':
            return
        if self.player is None:
            return

        # ── 处理键盘输入（使用 pygame.key.get_pressed 持续检测）──
        self.player.vx = 0.0
        self.player.vy = 0.0
        speed = self.player.speed

        keys = pygame.key.get_pressed()

        # WASD / 方向键 移动
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.player.vx = -speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.player.vx = speed
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.player.vy = -speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.player.vy = speed

        # 持续开火（空格按住时连射）
        if keys[pygame.K_SPACE]:
            self._player_shoot()

        # ── 更新玩家 ──
        self.player.update(dt, self.screen_width, self.screen_height)

        # ── 更新子弹 ──
        for bullet in self.bullets:
            bullet.update(dt)

        # ── 更新敌机 ──
        for enemy in self.enemies:
            enemy.update(dt)

        # ── 更新粒子 ──
        for particle in self.particles:
            particle.update(dt)

        # ── 敌机生成 ──
        self.enemy_spawn_timer += dt
        if self.enemy_spawn_timer >= self.enemy_spawn_interval:
            self.enemy_spawn_timer = 0.0
            self._spawn_enemy()

        # ── 碰撞检测 ──
        self._check_collisions()

        # ── 清理超出屏幕的实体 ──
        self._cleanup_offscreen_entities()

    # ──────────────────────────────────────────
    #  绘制函数
    # ──────────────────────────────────────────

    def draw(self) -> None:
        """根据当前状态分发绘制调用。

        由 run() 主循环每帧调用。
        """
        if self.state == 'welcome':
            self._draw_welcome()
        elif self.state == 'playing':
            self._draw_playing()
        elif self.state == 'game_over':
            self._draw_game_over()

    def _draw_background(self) -> None:
        """绘制纯黑色背景。"""
        self.screen.fill((0, 0, 0))

    def _draw_welcome(self) -> None:
        """绘制欢迎界面。

        使用纯几何图形绘制：
          - "飞机大战"标题：用 draw_line 绘制的大号汉字风格笔画组合
          - "按 回车键 开始游戏"提示文字（七段数码管风格）
          - 装饰性几何图形
        """
        self._draw_background()

        # 绘制星空背景作为装饰
        draw_star_field(self.screen, self.stars, self.screen_width, self.screen_height)

        # ── 绘制一架大型装饰飞机（放大版的玩家飞机造型）──
        cx, cy = self.screen_width // 2, 120
        scale = 1.8

        # 装饰飞机机身（与玩家相同的六边形，放大）
        fuselage_local = [
            (20, 0), (30, 0),
            (32, 32), (28, 42),
            (25, 55), (22, 42),
            (18, 32),
        ]
        fuselage_world = [(cx + (vx - 25) * scale, cy + vy * scale) for vx, vy in fuselage_local]
        fill_polygon(self.screen, fuselage_world, (100, 200, 100))

        # 装饰机翼
        lw_local = [(20, 12), (0, 24), (20, 26)]
        rw_local = [(30, 12), (50, 24), (30, 26)]
        lw_world = [(cx + (vx - 25) * scale, cy + vy * scale) for vx, vy in lw_local]
        rw_world = [(cx + (vx - 25) * scale, cy + vy * scale) for vx, vy in rw_local]
        fill_polygon(self.screen, lw_world, (180, 220, 180))
        fill_polygon(self.screen, rw_world, (180, 220, 180))

        # 装饰发动机喷口
        draw_circle(self.screen, int(cx - 5 * scale), int(cy + 35 * scale), 5, (100, 150, 255), fill=True)
        draw_circle(self.screen, int(cx + 5 * scale), int(cy + 35 * scale), 5, (100, 150, 255), fill=True)

        # 装饰驾驶舱
        draw_circle(self.screen, cx, int(cy + 14 * scale), 5, (150, 220, 255), fill=True)

        # ── 标题文字 ──
        title_y = 280
        # 画一条装饰线
        draw_line(self.screen, cx - 170, title_y, cx + 170, title_y, (0, 255, 100))
        draw_line(self.screen, cx - 170, title_y + 1, cx + 170, title_y + 1, (0, 200, 80))

        # ── 标题与操作说明（5×7 位图字体） ──
        self._draw_centered_text("AIRCRAFT BATTLE", title_y - 50, 3, (255, 255, 255))

        # 操作说明
        instr_y = 370
        self._draw_centered_text("WASD / ARROWS  MOVE", instr_y, 2, (180, 180, 180))
        self._draw_centered_text("SPACE  FIRE", instr_y + 25, 2, (180, 180, 180))

        # 开始和退出提示
        prompt_y = 460
        self._draw_centered_text("PRESS ENTER TO START", prompt_y, 2, (200, 200, 200))
        self._draw_centered_text("PRESS  ESC  TO  EXIT", prompt_y + 30, 2, (140, 140, 140))

        # 底部闪烁提示点
        t = pygame.time.get_ticks() * 0.001
        if int(t * 2) % 2 == 0:
            draw_circle(self.screen, cx, prompt_y + 65, 4, (255, 255, 100), fill=True)

    def _draw_playing(self) -> None:
        """绘制游戏画面。

        绘制顺序：
          1. 黑色背景
          2. 动态星空背景
          3. 所有活跃实体（玩家、敌机、子弹、粒子）
          4. HUD（血条 + 得分）
        """
        self._draw_background()

        # 星空背景
        draw_star_field(self.screen, self.stars, self.screen_width, self.screen_height)

        # 子弹
        for bullet in self.bullets:
            if bullet.active:
                bullet.draw(self.screen)

        # 敌机
        for enemy in self.enemies:
            if enemy.active:
                enemy.draw(self.screen)

        # 粒子特效
        for particle in self.particles:
            if particle.active:
                particle.draw(self.screen)

        # 玩家
        if self.player is not None:
            self.player.draw(self.screen)

        # ── HUD ──
        self._draw_hud()

    def _draw_game_over(self) -> None:
        """绘制游戏结束界面。

        显示：
          - 星空背景
          - "GAME OVER" 几何文字
          - 最终得分
          - "按回车键重新开始" 提示
        """
        self._draw_background()

        # 绘制残留粒子特效（继续播放）
        for particle in self.particles:
            if particle.active:
                particle.draw(self.screen)

        draw_star_field(self.screen, self.stars, self.screen_width, self.screen_height)

        cx = self.screen_width // 2
        cy = self.screen_height // 2

        # "GAME OVER" 文字
        self._draw_centered_text("GAME OVER", cy - 80, 3, (255, 80, 80))

        # 最终得分（位图字体居中显示）
        score_text = f"SCORE  {self.final_score}"
        self._draw_centered_text(score_text, cy - 10, 2, (255, 255, 100))

        # 重新开始提示
        prompt_y = cy + 60
        self._draw_centered_text("PRESS ENTER TO RESTART", prompt_y, 2, (200, 200, 200))
        self._draw_centered_text("PRESS  ESC  TO  EXIT", prompt_y + 30, 2, (140, 140, 140))

        t = pygame.time.get_ticks() * 0.001
        if int(t * 2) % 2 == 0:
            draw_circle(self.screen, cx, prompt_y + 65, 4, (255, 255, 100), fill=True)

    def _draw_hud(self) -> None:
        """绘制游戏 HUD（抬头显示）。

        左上角：血条（几何矩形）
        右上角：得分（七段数码管）
        """
        if self.player is None:
            return

        # 左上角：血条
        health_ratio = self.player.health / self.player.max_health
        # 血量颜色根据比例变化：绿 → 黄 → 红
        if health_ratio > 0.5:
            bar_color = (100, 255, 100)
        elif health_ratio > 0.25:
            bar_color = (255, 255, 80)
        else:
            bar_color = (255, 80, 80)

        draw_health_bar(
            self.screen,
            15, 15,
            150, 18,
            health_ratio,
            bar_color
        )

        # 右上角：得分（位图字体右对齐）
        score_str = str(self.score)
        scale = 3
        char_step = 5 * scale + scale  # = 18
        text_width_px = len(score_str) * char_step - scale
        score_x = self.screen_width - text_width_px - 15
        draw_bitmap_text(self.screen, score_str, score_x, 15, scale, (255, 255, 255))

    def _draw_centered_text(self, text: str, y: int,
                            scale: int, color: Tuple[int, int, int]) -> None:
        """在屏幕水平居中位置绘制位图文本。

        使用 graphics.draw_bitmap_text 函数绘制 5×7 位图字体，
        自动根据文本长度计算水平偏移以实现居中。

        Args:
            text: 待绘制的文本（大写字母、数字）
            y: 文本顶部的 y 坐标
            scale: 位图像素放大倍数
            color: RGB 颜色
        """
        char_step = 5 * scale + scale  # 字符宽度 + 间距
        text_width = len(text) * char_step - scale
        x = (self.screen_width - text_width) // 2
        draw_bitmap_text(self.screen, text, x, y, scale, color)

    # ──────────────────────────────────────────
    #  主循环
    # ──────────────────────────────────────────

    def run(self) -> None:
        """游戏主循环（事件 → 更新 → 绘制 → 双缓冲翻转）。

        循环流程：
          1. 计算帧时间 dt
          2. 处理 Pygame 事件队列
          3. 更新游戏状态（在 playing 状态下）
          4. 绘制当前画面
          5. 调用 pygame.display.flip() 实现双缓冲
          6. 时钟控制帧率 (60 FPS)

        双缓冲技术说明：
          pygame.display.flip() 将后台绘制缓冲区与前台显示缓冲区交换，
          避免直接在前台绘制导致的画面撕裂和闪烁。
        """
        running = True
        while running:
            dt = self.clock.tick(self._FPS) / 1000.0
            # 限制最大帧时间（避免卡顿后跳帧）
            if dt > 0.1:
                dt = 0.1

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                self.handle_event(event)

            if self.state == 'quit':
                running = False

            self.update(dt)

            # 在 game_over 状态下继续更新粒子（使其自然衰减消失）
            if self.state == 'game_over':
                for particle in self.particles:
                    particle.update(dt)
                self.particles = [p for p in self.particles if p.active]

            self.draw()

            # 双缓冲翻转
            pygame.display.flip()
