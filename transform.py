"""transform.py — 二维齐次坐标变换矩阵库

本模块实现了基于 3×3 齐次坐标矩阵的二维几何变换。
所有函数均为纯函数，无副作用、无全局状态。

支持的变换：
  - 单位矩阵
  - 平移 (Translation)
  - 旋转 (Rotation)
  - 缩放 (Scale)
  - 矩阵乘法、点变换、批量顶点变换
"""

import math
from typing import List, Tuple


# 类型别名
Matrix3x3 = List[List[float]]
Point2D = Tuple[float, float]
VertexList = List[Point2D]


def identity_matrix() -> Matrix3x3:
    """返回 3×3 单位矩阵。

    齐次坐标下的单位矩阵:
        [[1, 0, 0],
         [0, 1, 0],
         [0, 0, 1]]

    任何点与单位矩阵相乘保持不变。

    Returns:
        3×3 单位矩阵
    """
    return [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]


def translation_matrix(dx: float, dy: float) -> Matrix3x3:
    """返回二维平移变换矩阵。

    齐次坐标下的平移矩阵:
        [[1, 0, dx],
         [0, 1, dy],
         [0, 0, 1 ]]

    将点 (x, y) 平移 (dx, dy) 到 (x+dx, y+dy)。

    Args:
        dx: x 方向平移量
        dy: y 方向平移量

    Returns:
        3×3 平移变换矩阵
    """
    return [
        [1.0, 0.0, dx],
        [0.0, 1.0, dy],
        [0.0, 0.0, 1.0],
    ]


def rotation_matrix(angle: float) -> Matrix3x3:
    """返回绕原点旋转的二维旋转变换矩阵。

    齐次坐标下的旋转矩阵:
        [[cos(θ), -sin(θ), 0],
         [sin(θ),  cos(θ), 0],
         [0,       0,      1]]

    角度以弧度为单位，逆时针方向为正。

    Args:
        angle: 旋转角度（弧度），逆时针为正

    Returns:
        3×3 旋转变换矩阵
    """
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    return [
        [cos_a, -sin_a, 0.0],
        [sin_a,  cos_a, 0.0],
        [0.0,    0.0,   1.0],
    ]


def scale_matrix(sx: float, sy: float) -> Matrix3x3:
    """返回二维缩放变换矩阵。

    齐次坐标下的缩放矩阵:
        [[sx, 0,  0],
         [0,  sy, 0],
         [0,  0,  1]]

    Args:
        sx: x 方向缩放因子
        sy: y 方向缩放因子

    Returns:
        3×3 缩放变换矩阵
    """
    return [
        [sx,  0.0, 0.0],
        [0.0, sy,  0.0],
        [0.0, 0.0, 1.0],
    ]


def matrix_multiply(a: Matrix3x3, b: Matrix3x3) -> Matrix3x3:
    """计算两个 3×3 矩阵的乘积 C = A × B。

    使用标准矩阵乘法定义：
        C[i][j] = Σ(k=0..2) A[i][k] × B[k][j]

    注意：矩阵乘法不满足交换律，A×B ≠ B×A。
    复合变换从右到左应用：若先平移 T 再旋转 R，变换矩阵为 R × T。

    Args:
        a: 左矩阵 (3×3)
        b: 右矩阵 (3×3)

    Returns:
        乘积矩阵 C = A × B (3×3)
    """
    result: Matrix3x3 = [[0.0] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            result[i][j] = a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j]
    return result


def transform_point(point: Point2D, matrix: Matrix3x3) -> Point2D:
    """使用齐次坐标矩阵变换单个二维点。

    将点 (x, y) 扩展为齐次坐标 (x, y, 1)，与 3×3 变换矩阵相乘，
    得到变换后的坐标 (x', y')。

    公式：
        x' = matrix[0][0]*x + matrix[0][1]*y + matrix[0][2]
        y' = matrix[1][0]*x + matrix[1][1]*y + matrix[1][2]
        w' = matrix[2][0]*x + matrix[2][1]*y + matrix[2][2]

    透视除法：x'/w', y'/w'（w' 通常为 1）

    Args:
        point: 原始坐标 (x, y)
        matrix: 3×3 变换矩阵

    Returns:
        变换后的坐标 (x', y')
    """
    x, y = point
    x_new = matrix[0][0] * x + matrix[0][1] * y + matrix[0][2]
    y_new = matrix[1][0] * x + matrix[1][1] * y + matrix[1][2]
    w = matrix[2][0] * x + matrix[2][1] * y + matrix[2][2]
    if w != 0.0 and w != 1.0:
        x_new /= w
        y_new /= w
    return (x_new, y_new)


def transform_vertices(vertices: VertexList, matrix: Matrix3x3) -> VertexList:
    """使用齐次坐标矩阵批量变换顶点列表。

    对顶点列表中的每个点依次调用 transform_point，
    返回变换后的新列表（不修改原列表）。

    Args:
        vertices: 顶点坐标列表 [(x0,y0), (x1,y1), ...]
        matrix: 3×3 变换矩阵

    Returns:
        变换后的顶点列表
    """
    return [transform_point(v, matrix) for v in vertices]
