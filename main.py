"""飞机大战 — 计算机图形学课程大作业
=====================================

入口模块。初始化 Pygame 窗口并启动游戏主循环。

技术栈：
  - Python 3.x
  - Pygame（仅使用 Surface.set_at() 底层画点函数）

所有图形由自定义图形学算法绘制：
  Bresenham 直线、中点圆、扫描线填充、Cohen-Sutherland 裁剪、
  二维齐次坐标变换、AABB 碰撞检测、双缓冲技术。

Author: 计算机图形学课程大作业
"""

import pygame

from game import Game


def main() -> None:
    """程序入口函数。

    初始化 Pygame，创建游戏窗口 (800×600)，
    实例化 Game 控制器并启动主循环。
    """
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("飞机大战 - 计算机图形学课程大作业")
    game = Game(screen)
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()
