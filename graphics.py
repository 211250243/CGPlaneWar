"""graphics.py — 核心图形学算法模块

本模块实现了计算机图形学基础算法，所有绘制操作均通过底层 PutPixel
（即 Pygame 的 Surface.set_at()）实现，不调用任何高级绘图函数。

包含算法：
  - PutPixel 点绘制（含防御式边界检查）
  - Bresenham 直线生成
  - 中点圆算法（Midpoint Circle）
  - 扫描线填充（有序边表算法）
  - Cohen-Sutherland 线段裁剪
  - 星空背景、血条、七段数码管等辅助绘制函数
"""

import random
from typing import List, Tuple, Optional, Sequence

import pygame


# ──────────────────────────────────────────────
#  类型别名
# ──────────────────────────────────────────────

Color = Tuple[int, int, int]
Point = Tuple[int, int]
VertexList = Sequence[Tuple[float, float]]

# ──────────────────────────────────────────────
#  1. PutPixel — 基础画点函数
# ──────────────────────────────────────────────

def put_pixel(surface: pygame.Surface, x: int, y: int, color: Color) -> None:
    """在指定坐标绘制单个像素点。

    防御式编程：
      - 检查 surface 是否为有效的 pygame.Surface 对象
      - 检查 x, y 是否为整数类型且在屏幕范围内
      - 检查 color 是否为三元组且各分量在 [0, 255]
      - 任何检查不通过则静默返回，不抛出异常

    Args:
        surface: pygame 窗口表面对象
        x: 像素横坐标（整数）
        y: 像素纵坐标（整数）
        color: RGB 颜色三元组，每个分量 0~255
    """
    # 类型检查：surface 必须为 pygame.Surface
    if not isinstance(surface, pygame.Surface):
        return
    # 类型检查：color 必须为三元组
    if not isinstance(color, (tuple, list)) or len(color) != 3:
        return
    r, g, b = color
    if not all(isinstance(c, int) and 0 <= c <= 255 for c in (r, g, b)):
        return
    # 类型检查：坐标必须为整数
    if not isinstance(x, int) or not isinstance(y, int):
        return
    # 屏幕边界检查
    surf_width, surf_height = surface.get_size()
    if x < 0 or x >= surf_width or y < 0 or y >= surf_height:
        return
    # 通过所有检查，绘制像素
    surface.set_at((x, y), color)


# ──────────────────────────────────────────────
#  2. Bresenham 直线生成算法
# ──────────────────────────────────────────────

def draw_line(
    surface: pygame.Surface,
    x0: int, y0: int,
    x1: int, y1: int,
    color: Color
) -> None:
    """使用 Bresenham 直线算法绘制线段。

    算法原理：
      Bresenham 算法通过整数迭代和误差项累积，在像素网格上选择
      最接近理想直线的像素点。每步仅在 x 方向递增 1，通过决策参数
      pk 的符号决定 y 是否也递增 1，从而完全避免浮点运算。

    实现细节：
      采用通用 Bresenham，支持任意方向（包括 |Δy| > |Δx| 的陡峭线段）。
      当斜率的绝对值 > 1 时交换 x 和 y 的角色，绘制完再映射回去。

    时间复杂度：O(max(|dx|, |dy|))

    Args:
        surface: 绘制目标表面
        x0, y0: 线段起点坐标
        x1, y1: 线段终点坐标
        color: RGB 颜色
    """
    # 防御式编程：参数类型检查
    if not isinstance(surface, pygame.Surface):
        return
    if not all(isinstance(v, int) for v in (x0, y0, x1, y1)):
        return
    if not isinstance(color, (tuple, list)) or len(color) != 3:
        return

    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1

    # 判断斜率是否 > 1（陡峭），若是则交换 x 和 y
    steep = dy > dx
    if steep:
        dx, dy = dy, dx

    # 决策参数初始值
    pk = 2 * dy - dx

    cur_x, cur_y = x0, y0

    for _ in range(dx + 1):
        # 统一使用 (cur_x, cur_y)：
        # 在 steep 模式下 cur_y 追踪主轴(y)、cur_x 追踪副轴(x)，
        # 所以 (cur_x, cur_y) 始终对应真实的屏幕坐标 (x, y)
        put_pixel(surface, cur_x, cur_y, color)

        if pk >= 0:
            if steep:
                cur_x += sx
            else:
                cur_y += sy
            pk -= 2 * dx

        if steep:
            cur_y += sy
        else:
            cur_x += sx
        pk += 2 * dy


# ──────────────────────────────────────────────
#  3. 中点圆算法（Midpoint Circle）
# ──────────────────────────────────────────────

def draw_circle(
    surface: pygame.Surface,
    cx: int, cy: int, radius: int,
    color: Color,
    fill: bool = False
) -> None:
    """使用中点圆算法（Bresenham/Midpoint）绘制圆形。

    算法原理：
      利用圆的八对称性，只需计算第二八分圆（斜率 -1 到 0）
      上的点，然后通过对称映射生成其余七个八分圆的点。
      使用决策参数 pk 判断下一像素是选择东像素还是东南像素。

    决策参数递推：
      - 初始: pk = 1 - r
      - pk < 0:  pk += 2x + 3 (选择东)
      - pk >= 0: pk += 2(x - y) + 5 (选择东南), y -= 1

    fill=True 时，对每一对 (y, -x) 和 (y, x) 使用 draw_horizontal_line
    填充内部，实现实心圆。

    Args:
        surface: 绘制目标表面
        cx, cy: 圆心坐标
        radius: 半径（像素）
        color: RGB 颜色
        fill: 是否填充为实心圆
    """
    # 防御式编程
    if not isinstance(surface, pygame.Surface):
        return
    if not all(isinstance(v, int) for v in (cx, cy, radius)):
        return
    if radius <= 0:
        return
    if not isinstance(color, (tuple, list)) or len(color) != 3:
        return

    x = 0
    y = radius
    pk = 1 - radius  # 决策参数初始值

    while x <= y:
        # 利用八对称性绘制八个对称点
        if fill:
            # 实心圆：按行填充，对每一对对称点之间的水平范围画线
            _draw_horizontal_line(surface, cx - x, cx + x, cy - y, color)
            _draw_horizontal_line(surface, cx - x, cx + x, cy + y, color)
            _draw_horizontal_line(surface, cx - y, cx + y, cy - x, color)
            _draw_horizontal_line(surface, cx - y, cx + y, cy + x, color)
        else:
            put_pixel(surface, cx + x, cy - y, color)
            put_pixel(surface, cx - x, cy - y, color)
            put_pixel(surface, cx + x, cy + y, color)
            put_pixel(surface, cx - x, cy + y, color)
            put_pixel(surface, cx + y, cy - x, color)
            put_pixel(surface, cx - y, cy - x, color)
            put_pixel(surface, cx + y, cy + x, color)
            put_pixel(surface, cx - y, cy + x, color)

        if pk < 0:
            pk += 2 * x + 3
        else:
            pk += 2 * (x - y) + 5
            y -= 1
        x += 1


def _draw_horizontal_line(
    surface: pygame.Surface,
    x_start: int, x_end: int, y: int,
    color: Color
) -> None:
    """绘制水平线段（内部辅助函数，用于实心圆填充）。

    Args:
        surface: 绘制目标表面
        x_start: 左端点 x 坐标
        x_end: 右端点 x 坐标
        y: 水平线的 y 坐标
        color: RGB 颜色
    """
    surf_width, surf_height = surface.get_size()
    if y < 0 or y >= surf_height:
        return
    # 裁剪到屏幕范围
    left = max(0, x_start)
    right = min(surf_width - 1, x_end)
    for x in range(left, right + 1):
        put_pixel(surface, x, y, color)


# ──────────────────────────────────────────────
#  4. 扫描线填充算法（有序边表算法）
# ──────────────────────────────────────────────

def fill_polygon(
    surface: pygame.Surface,
    vertices: VertexList,
    color: Color
) -> None:
    """使用扫描线填充算法（有序边表算法）填充多边形内部。

    算法原理：
      1. 构建边表 (Edge Table, ET)：将多边形的每条边按其 y_min 归类，
         每条边记录 y_max, x_at_ymin, dx/dy（斜率倒数）。
      2. 构建活化边表 (Active Edge Table, AET)：从上到下逐条扫描线，
         将 ET 中 y_min == 当前扫描线 y 的边加入 AET。
      3. 对 AET 中的边按当前 x 排序，两两配对填充像素行。
      4. 更新 AET：y 递增，x += dx/dy，移除 y == y_max 的边。

    防御式编程：
      - 检查 vertices 是否至少有 3 个顶点
      - 每个顶点必须为 (x, y) 可迭代类型
      - 自动闭合多边形（首尾自动连接）

    Args:
        surface: 绘制目标表面
        vertices: 多边形顶点列表 [(x0,y0), (x1,y1), ...]
        color: 填充颜色 (R, G, B)
    """
    # 防御式编程：参数检查
    if not isinstance(surface, pygame.Surface):
        return
    if not isinstance(vertices, (list, tuple)):
        return
    if len(vertices) < 3:
        return
    if not isinstance(color, (tuple, list)) or len(color) != 3:
        return

    # 转换为 (x, y) 列表
    pts: List[Tuple[float, float]] = []
    for v in vertices:
        if not isinstance(v, (tuple, list)) or len(v) < 2:
            return
        pts.append((float(v[0]), float(v[1])))

    num_vertices = len(pts)

    # 计算多边形的 y 范围
    min_y = int(min(p[1] for p in pts))
    max_y = int(max(p[1] for p in pts))

    # 获取屏幕高度进行裁剪
    _, surf_height = surface.get_size()
    min_y = max(0, min_y)
    max_y = min(surf_height - 1, max_y)

    if min_y >= max_y:
        return

    # ── 构建边表 (Edge Table) ──
    # ET 是一个列表，索引为扫描线 y 坐标
    et_size = max_y + 1
    edge_table: List[List[dict]] = [[] for _ in range(et_size)]

    for i in range(num_vertices):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % num_vertices]

        # 跳过水平边（不会产生交点变化）
        if y1 == y2:
            continue

        # 确保 y1 < y2（边从上到下）
        if y1 > y2:
            x1, y1, x2, y2 = x2, y2, x1, y1

        # 跳过超出屏幕范围的边
        if y2 < 0 or y1 >= surf_height:
            continue

        # 计算斜率倒数 dx/dy
        dx_dy = (x2 - x1) / (y2 - y1)

        # 边记录
        edge = {
            'y_max': int(y2),
            'x': x1,
            'dx_dy': dx_dy,
        }

        insert_y = max(0, int(y1))
        if insert_y < len(edge_table):
            edge_table[insert_y].append(edge)

    # ── 逐条扫描线处理 ──
    active_edges: List[dict] = []

    for y in range(min_y, max_y + 1):
        # 将当前扫描线的边加入 AET
        if y < len(edge_table):
            for edge in edge_table[y]:
                active_edges.append(edge)

        # 移除 y == y_max 的边
        active_edges = [e for e in active_edges if e['y_max'] > y]

        # 按当前 x 坐标排序
        active_edges.sort(key=lambda e: e['x'])

        # 两两配对填充
        ae_len = len(active_edges)
        for i in range(0, ae_len - 1, 2):
            if i + 1 >= ae_len:
                break
            x_left = int(active_edges[i]['x'])
            x_right = int(active_edges[i + 1]['x'])

            # 裁剪到屏幕宽度
            surf_width, _ = surface.get_size()
            x_left = max(0, x_left)
            x_right = min(surf_width - 1, x_right)

            for x in range(x_left, x_right + 1):
                put_pixel(surface, x, y, color)

        # 更新 AET 中各边的 x（x += dx/dy）
        for edge in active_edges:
            edge['x'] += edge['dx_dy']


# ──────────────────────────────────────────────
#  5. 多边形边框绘制
# ──────────────────────────────────────────────

def draw_polygon(
    surface: pygame.Surface,
    vertices: VertexList,
    color: Color
) -> None:
    """使用 Bresenham 直线算法绘制多边形边框。

    依次连接 vertices 中相邻顶点，最后一条边连接首尾顶点。

    Args:
        surface: 绘制目标表面
        vertices: 多边形顶点列表
        color: RGB 颜色
    """
    if not isinstance(vertices, (list, tuple)) or len(vertices) < 2:
        return
    pts = [(int(v[0]), int(v[1])) for v in vertices]
    num = len(pts)
    for i in range(num):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % num]
        draw_line(surface, x0, y0, x1, y1, color)


# ──────────────────────────────────────────────
#  6. Cohen-Sutherland 线段裁剪算法
# ──────────────────────────────────────────────

# 区域编码（4 位二进制）：上下右左
_INSIDE = 0   # 0000
_LEFT   = 1   # 0001
_RIGHT  = 2   # 0010
_BOTTOM = 4   # 0100
_TOP    = 8   # 1000


def _compute_outcode(x: float, y: float,
                     xmin: float, ymin: float,
                     xmax: float, ymax: float) -> int:
    """计算点 (x, y) 相对于裁剪矩形的区域编码。

    Cohen-Sutherland 使用 4 位二进制编码表示点的位置：
      bit 0 (1): 左侧
      bit 1 (2): 右侧
      bit 2 (4): 下方
      bit 3 (8): 上方

    Args:
        x, y: 点坐标
        xmin, ymin: 裁剪矩形左下角
        xmax, ymax: 裁剪矩形右上角

    Returns:
        4 位区域编码（0 表示在矩形内部）
    """
    code = _INSIDE
    if x < xmin:
        code |= _LEFT
    elif x > xmax:
        code |= _RIGHT
    if y < ymin:
        code |= _BOTTOM
    elif y > ymax:
        code |= _TOP
    return code


def clip_line(
    x0: float, y0: float,
    x1: float, y1: float,
    xmin: float, ymin: float,
    xmax: float, ymax: float
) -> Optional[Tuple[float, float, float, float]]:
    """使用 Cohen-Sutherland 算法对线段进行矩形裁剪。

    算法原理：
      1. 分别计算两端点的 4 位区域编码。
      2. 若两端点编码均为 0（在矩形内），则整条线段可见，直接返回。
      3. 若两端点编码按位"与"（AND）不为 0，则两端点在同一侧外部，
         整条线段不可见，返回 None。
      4. 否则选择一个在矩形外的端点，计算其与矩形边界的交点，
         用交点替换该端点，重复上述过程。

    时间复杂度：最多 4 次迭代（对应 4 条边界）

    Args:
        x0, y0: 线段起点
        x1, y1: 线段终点
        xmin, ymin: 裁剪矩形左下角
        xmax, ymax: 裁剪矩形右上角

    Returns:
        裁剪后的线段端点 (nx0, ny0, nx1, ny1)；
        若线段完全不可见则返回 None
    """
    outcode0 = _compute_outcode(x0, y0, xmin, ymin, xmax, ymax)
    outcode1 = _compute_outcode(x1, y1, xmin, ymin, xmax, ymax)

    while True:
        if (outcode0 | outcode1) == 0:
            # 两端点都在矩形内 — 线段完全可见
            return (x0, y0, x1, y1)

        if (outcode0 & outcode1) != 0:
            # 两端点在同一侧外部 — 线段完全不可见
            return None

        # 选择一个在矩形外的端点进行裁剪
        outcode_out = outcode0 if outcode0 != 0 else outcode1

        x = 0.0
        y = 0.0

        # 计算线段与裁剪边界的交点
        if outcode_out & _TOP:
            x = x0 + (x1 - x0) * (ymax - y0) / (y1 - y0)
            y = ymax
        elif outcode_out & _BOTTOM:
            x = x0 + (x1 - x0) * (ymin - y0) / (y1 - y0)
            y = ymin
        elif outcode_out & _RIGHT:
            y = y0 + (y1 - y0) * (xmax - x0) / (x1 - x0)
            x = xmax
        elif outcode_out & _LEFT:
            y = y0 + (y1 - y0) * (xmin - x0) / (x1 - x0)
            x = xmin

        # 用交点替换外部端点
        if outcode_out == outcode0:
            x0, y0 = x, y
            outcode0 = _compute_outcode(x0, y0, xmin, ymin, xmax, ymax)
        else:
            x1, y1 = x, y
            outcode1 = _compute_outcode(x1, y1, xmin, ymin, xmax, ymax)


def is_outside_screen(
    obj_x: float, obj_y: float,
    obj_width: float, obj_height: float,
    screen_width: int, screen_height: int
) -> bool:
    """判断物体的包围盒是否完全超出屏幕范围。

    使用 Cohen-Sutherland 思想：取包围盒四个角点，
    若全部在屏幕外且编码相同（同侧），则物体完全不可见。

    此函数用于判断子弹和敌机是否需要被删除。

    Args:
        obj_x, obj_y: 物体左上角坐标
        obj_width, obj_height: 物体宽高
        screen_width, screen_height: 屏幕宽高

    Returns:
        True 表示物体完全超出屏幕
    """
    # 计算四个角点的 outcode
    corners = [
        (obj_x, obj_y),
        (obj_x + obj_width, obj_y),
        (obj_x, obj_y + obj_height),
        (obj_x + obj_width, obj_y + obj_height),
    ]
    outcodes = [
        _compute_outcode(cx, cy, 0, 0, screen_width - 1, screen_height - 1)
        for cx, cy in corners
    ]
    # 若所有角点在同一侧外部，对象完全不可见
    combined_and = outcodes[0]
    for oc in outcodes[1:]:
        combined_and &= oc
    return combined_and != 0


# ──────────────────────────────────────────────
#  7. 星空背景
# ──────────────────────────────────────────────

def draw_star_field(
    surface: pygame.Surface,
    stars: List[dict],
    screen_width: int,
    screen_height: int
) -> None:
    """绘制并更新动态滚动星空背景。

    算法原理：
      每颗星星是一个像素点，拥有随机的亮度（灰度值）和下落速度。
      每帧星星的 y 坐标 += 速度，当 y 超出屏幕底部时回绕到顶部。
      不同亮度和速度的星星产生远近层次感（视差效果）。

    Args:
        surface: 绘制目标表面
        stars: 星星列表，每颗星为 dict: {'x': int, 'y': float, 'speed': float, 'brightness': int}
        screen_width: 屏幕宽度
        screen_height: 屏幕高度
    """
    for star in stars:
        # 绘制当前星星
        bright = star['brightness']
        color = (bright, bright, bright)
        put_pixel(surface, int(star['x']), int(star['y']), color)
        # 更新位置
        star['y'] += star['speed']
        # 回绕到顶部
        if star['y'] >= screen_height:
            star['y'] = 0.0
            # 使用纯随机数重置 X，避免 id(star) 连续分配导致的位置聚集（白线）
            star['x'] = random.randint(0, screen_width - 1)


# ──────────────────────────────────────────────
#  8. 几何血条（纯 PutPixel 绘制）
# ──────────────────────────────────────────────

def draw_health_bar(
    surface: pygame.Surface,
    x: int, y: int,
    width: int, height: int,
    ratio: float,
    color: Color
) -> None:
    """使用几何图形绘制血条（外框 + 内部填充矩形）。

    整个血条由 draw_line 绘制外框 + fill_polygon 填充内部组成，
    不调用任何高级绘图 API。

    Args:
        surface: 绘制目标表面
        x, y: 血条左上角坐标
        width, height: 血条总宽度和高度
        ratio: 当前血量比例 (0.0 ~ 1.0)
        color: 血量颜色 (R, G, B)
    """
    ratio = max(0.0, min(1.0, ratio))
    # 绘制外框
    border_vertices = [
        (x, y),
        (x + width, y),
        (x + width, y + height),
        (x, y + height),
    ]
    draw_polygon(surface, border_vertices, (140, 140, 140))

    # 绘制内部血量填充
    fill_width = int(width * ratio)
    if fill_width > 0:
        fill_vertices = [
            (x + 1, y + 1),
            (x + fill_width, y + 1),
            (x + fill_width, y + height - 1),
            (x + 1, y + height - 1),
        ]
        fill_polygon(surface, fill_vertices, color)


# ──────────────────────────────────────────────
#  9. 七段数码管数字绘制
# ──────────────────────────────────────────────

# 七段数码管的段定义：a(上横), b(右上竖), c(右下竖), d(下横),
#                      e(左下竖), f(左上竖), g(中横)
# 每段由 (线段起点, 线段终点) 的相对偏移定义

_SEGMENT_DEFS = {
    'a': ((1, 0), (2, 0)),
    'b': ((2, 0), (2, 1)),
    'c': ((2, 1), (2, 2)),
    'd': ((1, 2), (2, 2)),
    'e': ((0, 1), (0, 2)),
    'f': ((0, 0), (0, 1)),
    'g': ((1, 1), (2, 1)),
}

# 数字 0-9 对应的点亮段
_DIGIT_SEGMENTS = {
    '0': ('a', 'b', 'c', 'd', 'e', 'f'),
    '1': ('b', 'c'),
    '2': ('a', 'b', 'd', 'e', 'g'),
    '3': ('a', 'b', 'c', 'd', 'g'),
    '4': ('b', 'c', 'f', 'g'),
    '5': ('a', 'c', 'd', 'f', 'g'),
    '6': ('a', 'c', 'd', 'e', 'f', 'g'),
    '7': ('a', 'b', 'c'),
    '8': ('a', 'b', 'c', 'd', 'e', 'f', 'g'),
    '9': ('a', 'b', 'c', 'd', 'f', 'g'),
}


def _draw_seven_segment_digit(
    surface: pygame.Surface,
    origin_x: int, origin_y: int,
    segment_width: int,
    digit: str,
    color: Color
) -> None:
    """在指定位置绘制单个七段数码管数字（0-9）。

    每个数字由最多 7 段线段组成，通过 Bresenham 直线绘制。

    Args:
        surface: 绘制目标表面
        origin_x, origin_y: 数字左上角坐标
        segment_width: 每段的边长（像素）
        digit: 字符 '0'~'9'
        color: RGB 颜色
    """
    if digit not in _DIGIT_SEGMENTS:
        return
    sw = segment_width
    for seg_name in _DIGIT_SEGMENTS[digit]:
        seg = _SEGMENT_DEFS[seg_name]
        (rx0, ry0), (rx1, ry1) = seg
        x0 = origin_x + rx0 * sw
        y0 = origin_y + ry0 * sw
        x1 = origin_x + rx1 * sw
        y1 = origin_y + ry1 * sw
        draw_line(surface, x0, y0, x1, y1, color)


# ──────────────────────────────────────────────
#  10. 5×7 位图字体渲染
# ──────────────────────────────────────────────

# 每个字符定义为 7 行 × 5 列的位图，每行编码为一个 5 位整数
_BITMAP_FONT_5X7 = {
    'A': [0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'B': [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    'C': [0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110],
    'D': [0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110],
    'E': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111],
    'F': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000],
    'G': [0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01110],
    'H': [0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'I': [0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    'J': [0b00111, 0b00001, 0b00001, 0b00001, 0b00001, 0b10001, 0b01110],
    'K': [0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001],
    'L': [0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111],
    'M': [0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001],
    'N': [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
    'O': [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'P': [0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000],
    'Q': [0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101],
    'R': [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    'S': [0b01110, 0b10001, 0b10000, 0b01110, 0b00001, 0b10001, 0b01110],
    'T': [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
    'U': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'V': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
    'W': [0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001],
    'X': [0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001],
    'Y': [0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100],
    'Z': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111],
    '0': [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
    '1': [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    '2': [0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b01000, 0b11111],
    '3': [0b01110, 0b10001, 0b00001, 0b00110, 0b00001, 0b10001, 0b01110],
    '4': [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
    '5': [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
    '6': [0b01110, 0b10001, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
    '7': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
    '8': [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
    '9': [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b10001, 0b01110],
    '-': [0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000],
    '.': [0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100],
    ':': [0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000],
    '!': [0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00000, 0b00100],
}


def draw_bitmap_text(
    surface: pygame.Surface,
    text: str,
    x: int, y: int,
    scale: int = 3,
    color: Color = (255, 255, 255)
) -> None:
    """使用 5×7 位图字体绘制文本。

    每个字符定义在一个 5×7 的像素网格上，网格中每个"开"像素
    被放大为 scale×scale 的实际屏幕像素块。全部通过 put_pixel 绘制。

    仅支持大写字母 A-Z、数字 0-9 和基本标点符号。

    Args:
        surface: 绘制目标表面
        text: 待绘制的文本字符串
        x: 起始 x 坐标（文本左上角）
        y: 起始 y 坐标（文本左上角）
        scale: 位图像素的放大倍数（默认 3，即每个字体像素占 3×3 屏幕像素）
        color: RGB 颜色
    """
    char_width = 5 * scale
    char_spacing = scale  # 字符间距
    char_step = char_width + char_spacing

    for idx, ch in enumerate(text):
        if ch == ' ':
            continue  # 空格直接跳过，自然产生间距
        if ch not in _BITMAP_FONT_5X7:
            continue

        bitmap = _BITMAP_FONT_5X7[ch]
        char_x = x + idx * char_step

        for row in range(7):
            row_data = bitmap[row]
            for col in range(5):
                # 检查当前位是否为 1（从最高位 bit 4 到最低位 bit 0）
                if row_data & (1 << (4 - col)):
                    px = char_x + col * scale
                    py = y + row * scale
                    for dy in range(scale):
                        for dx in range(scale):
                            put_pixel(surface, px + dx, py + dy, color)


def draw_score_text(
    surface: pygame.Surface,
    x: int, y: int,
    score: int,
    segment_width: int = 10,
    color: Color = (255, 255, 255)
) -> None:
    """使用七段数码管风格绘制得分数字。

    将数字按位拆分，从左到右依次绘制每个数码管数字。
    不使用 Pygame 字体渲染，纯几何绘制。

    Args:
        surface: 绘制目标表面
        x, y: 得分文本左上角坐标
        score: 要显示的整数得分
        segment_width: 每段边长（像素），默认 10
        color: RGB 颜色，默认白色
    """
    digits_str = str(score)
    digit_spacing = segment_width * 3 + 4  # 每个数字宽度 + 间距
    for i, ch in enumerate(digits_str):
        _draw_seven_segment_digit(
            surface,
            x + i * digit_spacing, y,
            segment_width, ch, color
        )
