"""entities.py — 游戏实体类模块

定义了"飞机大战"中所有游戏实体：
  - Player:  玩家飞机（键盘控制）
  - Enemy:   敌机（自动下落）
  - Bullet:  子弹（向上飞行）
  - Particle: 爆炸粒子特效（旋转 + 平移）

每个实体类封装自身所有状态（位置、速度、顶点定义、外观颜色等），
且均提供以下统一接口：
  - update(dt): 按时间步长更新状态
  - draw(surface): 使用 graphics 模块绘制自身
  - get_aabb(): 返回轴对齐包围盒 (AABB) 用于碰撞检测
"""

import math
import random
from typing import List, Optional, Tuple

from graphics import draw_circle, draw_line, fill_polygon
from transform import (
    rotation_matrix,
    transform_vertices,
    translation_matrix,
    matrix_multiply,
)

# ──────────────────────────────────────────────
#  颜色常量（模块级常量，非全局变量）
# ──────────────────────────────────────────────

_PLAYER_BODY_COLOR = (100, 200, 100)   # 机身：绿色
_PLAYER_WING_COLOR = (180, 220, 180)   # 机翼：浅绿
_PLAYER_ENGINE_COLOR = (100, 150, 255) # 喷口：蓝色
_ENEMY_BODY_COLOR = (220, 80, 80)      # 敌机机身：红色
_ENEMY_WING_COLOR = (240, 140, 140)    # 敌机机翼：浅红
_ENEMY_ENGINE_COLOR = (255, 200, 80)   # 敌机喷口：橙色
_BULLET_COLOR = (255, 255, 100)        # 子弹：黄色
_PARTICLE_COLORS = [
    (255, 200, 50),
    (255, 150, 50),
    (255, 100, 30),
    (255, 200, 100),
    (255, 255, 150),
]


class Player:
    """玩家飞机实体。

    飞机由几何图形组合绘制：
      - 三角形机身（扫描线填充）
      - 两个矩形机翼（扫描线填充）
      - 圆形发动机喷口（中点圆算法）

    Attributes:
        x, y: 飞机锚点（左上角参考坐标）
        vx, vy: x 和 y 方向速度
        health: 当前生命值
        max_health: 最大生命值
        width, height: 飞机包围盒宽高
        shoot_cooldown: 射击冷却时间（秒）
        shoot_timer: 射击计时器
        speed: 移动速度（像素/秒）
        vertices: 机身顶点（相对坐标）
    """

    def __init__(self, x: float, y: float):
        """初始化玩家飞机。

        Args:
            x: 初始 x 坐标
            y: 初始 y 坐标
        """
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.width = 50
        self.height = 60
        self.health = 5
        self.max_health = 5
        self.speed = 300.0  # 像素/秒
        self.shoot_cooldown = 0.25  # 最大射速：每秒 4 发
        self.shoot_timer = 0.0

        # 机身：长六边形（机头朝上，机尾朝下）
        self.fuselage: List[Tuple[float, float]] = [
            (20, 0),    # 机头尖端
            (30, 0),
            (32, 32),   # 机身右侧
            (28, 42),   # 垂直尾翼右
            (25, 55),   # 尾翼尖端
            (22, 42),   # 垂直尾翼左
            (18, 32),   # 机身左侧
        ]

        # 左右机翼（三角形，左翼尖端留 2px 边距防止左边缘白线）
        self.left_wing: List[Tuple[float, float]] = [
            (20, 12),
            (2, 24),
            (20, 26),
        ]
        self.right_wing: List[Tuple[float, float]] = [
            (30, 12),
            (48, 24),
            (30, 26),
        ]

        # 发动机喷口圆心（相对坐标）
        self.engine_centers: List[Tuple[float, float]] = [
            (18, 34),
            (32, 34),
        ]
        self.engine_radius = 4

    # ── 获取世界坐标 ──

    def _world_verts(self, verts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """将相对坐标顶点列表转换为世界坐标。

        Args:
            verts: 相对坐标顶点列表

        Returns:
            世界坐标顶点列表
        """
        return [(self.x + vx, self.y + vy) for vx, vy in verts]

    # ── 更新状态 ──

    def update(self, dt: float, screen_width: int, screen_height: int) -> None:
        """更新玩家飞机状态。

        使用平移变换矩阵更新飞机位置，并将飞机限制在屏幕边界内。
        射击计时器同时更新。

        Args:
            dt: 时间步长（秒）
            screen_width: 屏幕宽度
            screen_height: 屏幕高度
        """
        # 使用平移矩阵更新位置
        trans = translation_matrix(self.vx * dt, self.vy * dt)
        new_pos = transform_vertices([(self.x, self.y)], trans)
        self.x, self.y = new_pos[0]

        # 屏幕边界限制
        if self.x < 0:
            self.x = 0
        if self.x > screen_width - self.width:
            self.x = screen_width - self.width
        if self.y < 0:
            self.y = 0
        if self.y > screen_height - self.height:
            self.y = screen_height - self.height

        # 更新射击计时器
        if self.shoot_timer > 0:
            self.shoot_timer -= dt

    # ── 射击 ──

    def shoot(self) -> List['Bullet']:
        """尝试发射子弹。

        若射击计时器 <= 0，则在飞机顶部生成两发子弹，
        并重置射击计时器。

        Returns:
            新生成的子弹列表（可能为空）
        """
        if self.shoot_timer > 0:
            return []
        self.shoot_timer = self.shoot_cooldown
        bullet_x_offsets = [12, 35]  # 两发子弹的 x 偏移
        bullets = []
        for x_off in bullet_x_offsets:
            bullet = Bullet(
                self.x + x_off,
                self.y - 5,
                vy=-500.0  # 向上飞行
            )
            bullets.append(bullet)
        return bullets

    # ── AABB 碰撞包围盒 ──

    def get_aabb(self) -> Tuple[float, float, float, float]:
        """返回玩家飞机的轴对齐包围盒 (AABB)。

        Returns:
            (min_x, min_y, max_x, max_y)
        """
        return (self.x, self.y, self.x + self.width, self.y + self.height)

    # ── 绘制 ──

    def draw(self, surface: 'pygame.Surface') -> None:
        """使用底层图形学算法绘制玩家飞机。

        绘制顺序：
          1. 机身三角形（填充 + 边框）
          2. 左机翼（填充）
          3. 右机翼（填充）
          4. 两个发动机喷口（实心圆）

        Args:
            surface: Pygame 窗口表面
        """
        # 机身
        body_verts = self._world_verts(self.fuselage)
        fill_polygon(surface, body_verts, _PLAYER_BODY_COLOR)

        # 机翼（仅填充，无边框）
        fill_polygon(surface, self._world_verts(self.left_wing), _PLAYER_WING_COLOR)
        fill_polygon(surface, self._world_verts(self.right_wing), _PLAYER_WING_COLOR)

        # 驾驶舱（小圆点装饰）
        draw_circle(
            surface,
            int(self.x + 25), int(self.y + 14),
            4,
            (150, 220, 255),
            fill=True
        )

        # 发动机喷口
        for ecx, ecy in self.engine_centers:
            draw_circle(
                surface,
                int(self.x + ecx), int(self.y + ecy),
                self.engine_radius,
                _PLAYER_ENGINE_COLOR,
                fill=True
            )


class Enemy:
    """敌机实体。

    敌机由几何图形组合绘制（与玩家飞机样式相似但颜色为红色系）：
      - 倒三角形机身（扫描线填充）
      - 两个矩形机翼（扫描线填充）
      - 圆形喷口（中点圆算法）

    Attributes:
        x, y: 敌机锚点坐标
        vy: 下落速度（像素/秒）
        width, height: 敌机包围盒宽高
        active: 是否活跃（False 表示已被击毁或超出屏幕）
        vertices: 机身顶点（相对坐标）
    """

    def __init__(self, x: float, y: float, vy: float = 0.0):
        """初始化敌机。

        Args:
            x: 初始 x 坐标（屏幕顶部随机位置）
            y: 初始 y 坐标
            vy: 下落速度（像素/秒），默认 150~250 随机
        """
        self.x = x
        self.y = y
        self.vy = vy if vy != 0.0 else random.uniform(150.0, 250.0)
        self.width = 50
        self.height = 55
        self.active = True

        # 机身：六边形（机头朝下）
        self.fuselage: List[Tuple[float, float]] = [
            (18, 0),    # 顶部
            (32, 0),
            (32, 18),   # 右侧
            (28, 30),   # 尾翼右
            (25, 55),   # 机头尖端（朝下）
            (22, 30),   # 尾翼左
            (18, 18),   # 左侧
        ]

        # 左右机翼（三角形，左翼留边距防止越界）
        self.left_wing: List[Tuple[float, float]] = [
            (20, 14),
            (0, 8),
            (20, 24),
        ]
        self.right_wing: List[Tuple[float, float]] = [
            (30, 14),
            (50, 8),
            (30, 24),
        ]

        # 发动机喷口
        self.engine_centers: List[Tuple[float, float]] = [
            (17, 40),
            (33, 40),
        ]
        self.engine_radius = 3

    # ── 世界坐标转换 ──

    def _world_verts(self, verts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """将相对坐标顶点转换为世界坐标。

        Args:
            verts: 相对坐标顶点列表

        Returns:
            世界坐标顶点列表
        """
        return [(self.x + vx, self.y + vy) for vx, vy in verts]

    # ── 更新状态 ──

    def update(self, dt: float) -> None:
        """更新敌机位置（向下移动）。

        使用平移变换矩阵实现位置的更新。

        Args:
            dt: 时间步长（秒）
        """
        trans = translation_matrix(0, self.vy * dt)
        new_pos = transform_vertices([(self.x, self.y)], trans)
        self.x, self.y = new_pos[0]

    # ── AABB ──

    def get_aabb(self) -> Tuple[float, float, float, float]:
        """返回敌机的轴对齐包围盒。

        由于机翼可能超出机身宽度，使用一个略大的包围盒。

        Returns:
            (min_x, min_y, max_x, max_y)
        """
        return (
            self.x - 8, self.y,
            self.x + self.width + 8, self.y + self.height
        )

    # ── 绘制 ──

    def draw(self, surface: 'pygame.Surface') -> None:
        """使用底层图形学算法绘制敌机。

        绘制顺序：
          1. 机身三角形（填充 + 边框）
          2. 左右机翼（填充）
          3. 发动机喷口（实心圆）

        Args:
            surface: Pygame 窗口表面
        """
        # 机身（仅填充，无边框）
        body_verts = self._world_verts(self.fuselage)
        fill_polygon(surface, body_verts, _ENEMY_BODY_COLOR)

        # 机翼
        fill_polygon(surface, self._world_verts(self.left_wing), _ENEMY_WING_COLOR)
        fill_polygon(surface, self._world_verts(self.right_wing), _ENEMY_WING_COLOR)

        # 座舱（小圆）
        draw_circle(
            surface,
            int(self.x + 25), int(self.y + 25),
            4,
            (255, 200, 150),
            fill=True
        )

        # 喷口
        for ecx, ecy in self.engine_centers:
            draw_circle(
                surface,
                int(self.x + ecx), int(self.y + ecy),
                self.engine_radius,
                _ENEMY_ENGINE_COLOR,
                fill=True
            )


class Bullet:
    """子弹实体。

    子弹为小型实心圆，使用中点圆算法绘制。
    向上飞行，超出屏幕后标记为 inactive。

    Attributes:
        x, y: 子弹圆心坐标
        vy: 垂直速度（负值 = 向上）
        vx: 水平速度
        radius: 子弹半径
        color: 子弹颜色
        active: 是否活跃
    """

    def __init__(self, x: float, y: float,
                 vy: float = -400.0, vx: float = 0.0,
                 radius: int = 3, color: Tuple[int, int, int] = _BULLET_COLOR):
        """初始化子弹。

        Args:
            x: 初始 x 坐标
            y: 初始 y 坐标
            vy: y 方向速度
            vx: x 方向速度
            radius: 子弹半径
            color: 子弹颜色
        """
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color
        self.active = True

    # ── 更新 ──

    def update(self, dt: float) -> None:
        """更新子弹位置（向上移动）。

        使用平移变换矩阵更新坐标。

        Args:
            dt: 时间步长（秒）
        """
        trans = translation_matrix(self.vx * dt, self.vy * dt)
        new_pos = transform_vertices([(self.x, self.y)], trans)
        self.x, self.y = new_pos[0]

    # ── AABB ──

    def get_aabb(self) -> Tuple[float, float, float, float]:
        """返回子弹的轴对齐包围盒。

        圆形包围盒近似为正方形 AABB。

        Returns:
            (min_x, min_y, max_x, max_y)
        """
        r = self.radius
        return (self.x - r, self.y - r, self.x + r, self.y + r)

    # ── 绘制 ──

    def draw(self, surface: 'pygame.Surface') -> None:
        """绘制子弹（实心圆，中点圆算法）。

        Args:
            surface: Pygame 窗口表面
        """
        draw_circle(
            surface,
            int(self.x), int(self.y),
            self.radius,
            self.color,
            fill=True
        )


class Particle:
    """爆炸粒子特效实体。

    每颗粒子是随机形状的几何碎片（小三角形或线段），
    通过平移 + 旋转矩阵组合变换实现飞散和旋转动画效果。

    Attributes:
        x, y: 粒子位置
        vx, vy: 粒子速度（飞散方向）
        vertices: 碎片的相对坐标顶点
        rotation_angle: 当前旋转角度（弧度）
        rotation_speed: 旋转角速度（弧度/秒）
        lifetime: 剩余存活时间（秒）
        max_lifetime: 最大存活时间（秒）
        color: 粒子颜色
        active: 是否活跃
    """

    def __init__(self, x: float, y: float,
                 vx: float, vy: float,
                 vertices: List[Tuple[float, float]],
                 rotation_speed: float,
                 lifetime: float,
                 color: Tuple[int, int, int]):
        """初始化爆炸粒子。

        Args:
            x: 初始 x 坐标
            y: 初始 y 坐标
            vx: x 方向飞散速度
            vy: y 方向飞散速度
            vertices: 碎片顶点（相对坐标）
            rotation_speed: 旋转速度（弧度/秒）
            lifetime: 存活时间（秒）
            color: RGB 颜色
        """
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.vertices = vertices
        self.rotation_angle = random.uniform(0, math.pi * 2)
        self.rotation_speed = rotation_speed
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.color = color
        self.active = True

    # ── 更新 ──

    def update(self, dt: float) -> None:
        """更新粒子状态。

        每帧执行以下变换（使用齐次坐标矩阵）：
          1. 局部旋转：对碎片顶点应用旋转矩阵
          2. 世界平移：对整个粒子应用平移矩阵
          3. 减少生命周期

        Args:
            dt: 时间步长（秒）
        """
        # 更新旋转角度
        self.rotation_angle += self.rotation_speed * dt

        # 平移
        trans = translation_matrix(self.vx * dt, self.vy * dt)
        new_pos = transform_vertices([(self.x, self.y)], trans)
        self.x, self.y = new_pos[0]

        # 衰减
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.active = False

    # ── AABB ──

    def get_aabb(self) -> Tuple[float, float, float, float]:
        """返回粒子的轴对齐包围盒（用于判断是否在屏幕内）。

        Returns:
            (min_x, min_y, max_x, max_y)
        """
        # 粒子很小，用半径 8 近似
        return (self.x - 8, self.y - 8, self.x + 8, self.y + 8)

    # ── 绘制 ──

    def draw(self, surface: 'pygame.Surface') -> None:
        """绘制粒子碎片。

        对碎片的相对坐标顶点应用旋转变换矩阵，
        再将结果平移到粒子的世界位置，最后用 draw_line 绘制。

        Args:
            surface: Pygame 窗口表面
        """
        # 组合变换：先旋转，再平移到世界位置
        rot_mat = rotation_matrix(self.rotation_angle)
        rotated = transform_vertices(self.vertices, rot_mat)
        trans_mat = translation_matrix(self.x, self.y)
        world_verts = transform_vertices(rotated, trans_mat)

        # 根据生命周期调整透明度（颜色变暗模拟消失）
        alpha = self.lifetime / self.max_lifetime
        color = (
            int(self.color[0] * alpha),
            int(self.color[1] * alpha),
            int(self.color[2] * alpha),
        )

        # 用线段连接碎片顶点
        if len(world_verts) >= 2:
            for i in range(len(world_verts) - 1):
                x0 = int(world_verts[i][0])
                y0 = int(world_verts[i][1])
                x1 = int(world_verts[i + 1][0])
                y1 = int(world_verts[i + 1][1])
                draw_line(surface, x0, y0, x1, y1, color)
            # 闭合多边形
            if len(world_verts) >= 3:
                x0 = int(world_verts[-1][0])
                y0 = int(world_verts[-1][1])
                x1 = int(world_verts[0][0])
                y1 = int(world_verts[0][1])
                draw_line(surface, x0, y0, x1, y1, color)


def create_explosion(x: float, y: float,
                     num_particles: int = 12) -> List[Particle]:
    """在指定位置生成爆炸粒子特效。

    每个粒子有随机的飞散方向、速度、旋转速度和几何碎片形状。
    模拟敌机被击毁时的爆炸视觉效果。

    Args:
        x: 爆炸中心 x 坐标
        y: 爆炸中心 y 坐标
        num_particles: 粒子数量，默认 12

    Returns:
        新生成的粒子列表
    """
    particles: List[Particle] = []
    for _ in range(num_particles):
        # 随机飞散方向（圆内均匀分布）
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(80.0, 250.0)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed

        # 随机碎片形状（2~4 个顶点的小三角形/线段）
        num_verts = random.randint(2, 4)
        verts: List[Tuple[float, float]] = []
        for _ in range(num_verts):
            verts.append((
                random.uniform(-6, 6),
                random.uniform(-6, 6),
            ))

        rotation_speed = random.uniform(-8.0, 8.0)
        lifetime = random.uniform(0.3, 0.8)
        color = random.choice(_PARTICLE_COLORS)

        particle = Particle(
            x, y, vx, vy,
            verts, rotation_speed, lifetime, color
        )
        particles.append(particle)

    return particles
