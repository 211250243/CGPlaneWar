# 飞机大战 — 计算机图形学课程大作业

> 基于底层 PutPixel 图形学算法从零实现的 2D 射击游戏

---

## 1. 软硬件环境及配置方法

### 1.1 硬件环境

| 项目 | 配置 |
|------|------|
| CPU | Intel Core i5 / AMD Ryzen 5 及以上 |
| 内存 | 8 GB 及以上 |
| 显卡 | 集成显卡即可（无 GPU 加速需求） |
| 操作系统 | Windows 10/11、macOS、Linux |

### 1.2 软件环境

| 软件 | 版本 | 用途 |
|------|------|------|
| Python | 3.9+ | 编程语言 |
| Pygame | 2.6.1 | 仅提供窗口创建、事件处理和 `Surface.set_at()` 底层画点函数 |
| 编辑器 | VS Code / PyCharm | 代码编写与调试 |

### 1.3 环境配置步骤

**步骤 1：安装 Python**

从 [https://www.python.org/downloads/](https://www.python.org/downloads/) 下载并安装 Python 3.9 或更高版本。安装时勾选"Add Python to PATH"。

![alt text](imgs/image-1.png)

**步骤 2：创建虚拟环境（推荐）**

打开终端（命令提示符 / PowerShell），进入项目目录：

```bash
cd d:\Development\Game
python -m venv venv
```

**步骤 3：激活虚拟环境**

Windows:
```bash
venv\Scripts\activate
```

macOS / Linux:
```bash
source venv/bin/activate
```

![alt text](imgs/image.png)

**步骤 4：安装 Pygame**

```bash
pip install pygame
```

![alt text](imgs/image-2.png)

**步骤 5：运行游戏**

```bash
python main.py
```

---

## 2. 关键技术、算法和难点问题

### 2.1 关键算法原理

本项目的核心约束是：**只能使用 `Surface.set_at(x, y, color)`（即 PutPixel）这一个底层画点函数**，所有几何图形的绘制必须由手写图形学算法完成。以下逐一阐述各算法的数学原理与实现。

---

#### 2.1.1 Bresenham 直线生成算法

**算法思想**

Bresenham 直线算法是一种仅使用整数加减和位运算的栅格化直线算法，由 Jack Bresenham 于 1962 年提出。其核心思想是：每次在 x 方向前进 1 个像素，通过一个整数决策参数（decision parameter）的符号来判断 y 坐标是否需要 ±1，从而选择最接近理想直线的像素点。

**数学推导**

设线段从 (x₀, y₀) 到 (x₁, y₁)，定义：

- Δx = |x₁ - x₀|，Δy = |y₁ - y₀|
- 初始决策参数：p₀ = 2Δy - Δx

对于 0 ≤ 斜率 ≤ 1 的情况，递推公式为：

- 若 pₖ < 0：下一像素为 (xₖ+1, yₖ)，pₖ₊₁ = pₖ + 2Δy
- 若 pₖ ≥ 0：下一像素为 (xₖ+1, yₖ+1)，pₖ₊₁ = pₖ + 2Δy - 2Δx

对于其他斜率范围（陡峭线段、负斜率），通过坐标轴交换和步进方向调整来统一处理，形成"通用 Bresenham"算法。

**核心伪代码**

```
算法：BresenhamLine(x0, y0, x1, y1, color)
输入：起点 (x0,y0)，终点 (x1,y1)，颜色 color
输出：在屏幕上绘制一条直线段

1.  dx ← |x1 - x0|,  dy ← |y1 - y0|
2.  sx ← (x0 < x1) ? 1 : -1
3.  sy ← (y0 < y1) ? 1 : -1
4.  steep ← (dy > dx)                    // 判断是否为陡峭线段
5.  if steep then swap(dx, dy)           // 交换 x 和 y 的角色
6.  pk ← 2*dy - dx                        // 决策参数初始值
7.  cur_x ← x0, cur_y ← y0
8.  for i ← 0 to dx do
9.      if steep then PutPixel(cur_y, cur_x, color)
10.     else PutPixel(cur_x, cur_y, color)
11.     if pk ≥ 0 then
12.         if steep then cur_x ← cur_x + sx
13.         else cur_y ← cur_y + sy
14.         pk ← pk - 2*dx
15.     if steep then cur_y ← cur_y + sy
16.     else cur_x ← cur_x + sx
17.     pk ← pk + 2*dy
```

**时间复杂度**：O(max(|Δx|, |Δy|))，每步仅需整数加法和比较。

---

#### 2.1.2 中点圆算法（Midpoint Circle Algorithm）

**算法思想**

中点圆算法（Bresenham 圆算法）利用圆的八对称性（eight-way symmetry），只需计算第二八分圆（slope from 0 to -1，即 45° 到 90° 范围）上的像素点，其余七个八分圆的点通过对称映射得到。

**数学推导**

圆方程：x² + y² = r²

定义圆函数 F(x, y) = x² + y² - r²：
- F(x, y) = 0：点在圆上
- F(x, y) < 0：点在圆内
- F(x, y) > 0：点在圆外

从 (0, r) 开始，在每一步中通过决策参数 pₖ = F(xₖ + 1, yₖ - ½) 的正负来判断 y 是否需要递减。

初始决策参数：p₀ = F(1, r - ½) = 1 + (r - ½)² - r² = 1.25 - r

使用整数化技巧（乘以 4 后取整），实际使用 p₀ = 1 - r。

递推公式：

- 若 pₖ < 0：选择东像素 (xₖ+1, yₖ)，pₖ₊₁ = pₖ + 2xₖ₊₁ + 1
- 若 pₖ ≥ 0：选择东南像素 (xₖ+1, yₖ-1)，pₖ₊₁ = pₖ + 2xₖ₊₁ + 1 - 2yₖ₊₁

替换为递推形式（减少乘法）：

- pₖ < 0：pₖ₊₁ = pₖ + 2xₖ + 3
- pₖ ≥ 0：pₖ₊₁ = pₖ + 2(xₖ - yₖ) + 5

**八对称性映射**

已知八分圆上一点 (x, y)，通过对称性得到全部 8 个对称点：

```
(x, y), (-x, y), (x, -y), (-x, -y),
(y, x), (-y, x), (y, -x), (-y, -x)
```

**核心伪代码**

```
算法：MidpointCircle(cx, cy, r, color, fill)
输入：圆心 (cx,cy)，半径 r，颜色 color，是否填充 fill
输出：绘制圆形

1.  x ← 0,  y ← r
2.  pk ← 1 - r                           // 决策参数初始值
3.  while x ≤ y do
4.      if fill then
5.          对每对对称点之间绘制水平线段   // 实心圆填充
6.      else
7.          利用八对称性绘制 8 个 PutPixel 点
8.      if pk < 0 then
9.          pk ← pk + 2*x + 3
10.     else
11.         pk ← pk + 2*(x - y) + 5
12.         y ← y - 1
13.     x ← x + 1
```

---

#### 2.1.3 扫描线填充算法（有序边表算法）

**算法思想**

扫描线填充算法（Scan-Line Fill with Ordered Edge Table）是多边形区域填充的标准算法，广泛用于计算机图形学和 SVG/PDF 渲染器。其核心思想是逐条扫描线（按 y 递增）计算多边形内部需要填充的水平像素段，通过维护活化边表（Active Edge Table, AET）来追踪扫描线与多边形边界的交点。

**数据结构和流程**

1. **边表（Edge Table, ET）**：以 y 坐标为索引的桶数组。对多边形的每条非水平边，按其 y_min 值放入对应桶中。每条边记录：`{y_max, x_at_ymin, dx/dy}`，其中 `dx/dy` 是斜率的倒数（每增加一行 y 时 x 的增量）。

2. **活化边表（Active Edge Table, AET）**：当前扫描线穿过的所有边的集合。从 ET 中取出 y_min == 当前 y 的边加入 AET。

3. **填充过程**：
   - 从 y = y_min 到 y = y_max 逐行扫描
   - 将 ET[y] 中的边加入 AET
   - 按当前 x 坐标对 AET 排序
   - 两两配对绘制水平线段（x₀ → x₁, x₂ → x₃, ...）
   - y++，AET 中各边的 x += dx/dy
   - 移除 y_max == y 的边

**核心伪代码**

```
算法：ScanlineFill(vertices, color)
输入：多边形顶点列表 vertices，填充颜色 color
输出：填充多边形内部区域

1.  计算 min_y = min(vertices.y), max_y = max(vertices.y)
2.  构建边表 ET（大小为 max_y + 1 的桶数组）
3.  for 多边形的每条边 (vᵢ, vᵢ₊₁) do
4.      if yᵢ == yᵢ₊₁ then continue        // 跳过水平边
5.      确保 y_low < y_high
6.      dx_dy ← (x_high - x_low) / (y_high - y_low)
7.      将 {y_max=y_high, x=x_low, dx_dy} 加入 ET[y_low]
8.  AET ← []                                // 活化边表
9.  for y ← min_y to max_y do
10.     将 ET[y] 中的所有边加入 AET
11.     按 x 坐标从小到大排序 AET
12.     移除 AET 中 y_max == y 的边
13.     for i ← 0 to |AET|-1 step 2 do      // 两两配对
14.         for x ← AET[i].x to AET[i+1].x do
15.             PutPixel(x, y, color)
16.     for AET 中的每条边 do
17.         edge.x ← edge.x + edge.dx_dy
```

**时间复杂度**：O(n·log n + n·k)，其中 n 为顶点数，k 为扫描线行数。

---

#### 2.1.4 Cohen-Sutherland 线段裁剪算法

**算法思想**

Cohen-Sutherland 算法由 Danny Cohen 和 Ivan Sutherland 于 1967 年提出，是计算机图形学中最经典的线段裁剪算法。它使用 4 位区域编码（region code / outcode）将二维平面相对于裁剪矩形分为 9 个区域，通过位运算快速判断线段的可见性，并通过求交计算完成裁剪。

**区域编码（4 位二进制）**

```
        1001 | 1000 | 1010
        ─────┼──────┼─────
        0001 | 0000 | 0010
        ─────┼──────┼─────
        0101 | 0100 | 0110
```

| 位 | 值 | 含义 |
|----|-----|------|
| bit 0 | 1 (LEFT) | x < x_min |
| bit 1 | 2 (RIGHT) | x > x_max |
| bit 2 | 4 (BOTTOM) | y < y_min |
| bit 3 | 8 (TOP) | y > y_max |

**三种情况的判定**

1. **完全可见**：两端点编码均为 0000（逐位 OR 结果 = 0），线段完全在矩形内。
2. **完全不可见**：两端点编码逐位 AND 结果 ≠ 0，说明两端点位于裁剪矩形的同一侧外部。
3. **部分可见**：其余情况，需要计算线段与裁剪边界的交点，替换外部端点后重新判断。

**交点计算**

以裁剪矩形的上边界（y = y_max）为例：

```
x_intersect = x₀ + (x₁ - x₀) × (y_max - y₀) / (y₁ - y₀)
y_intersect = y_max
```

其余三条边界同理。

**核心伪代码**

```
算法：CohenSutherlandClip(x0, y0, x1, y1, xmin, ymin, xmax, ymax)
输入：线段端点 (x0,y0), (x1,y1)，裁剪矩形边界
输出：裁剪后的线段端点，或 None（完全不可见）

1.  out0 ← ComputeOutCode(x0, y0)
2.  out1 ← ComputeOutCode(x1, y1)
3.  loop
4.      if (out0 | out1) == 0 then         // 两端都在矩形内
5.          return (x0, y0, x1, y1)
6.      if (out0 & out1) != 0 then          // 两端在同一侧外部
7.          return None
8.      out_out ← (out0 != 0) ? out0 : out1
9.      if out_out & TOP then               // 与上边界求交
10.         x ← x0 + (x1 - x0) * (ymax - y0) / (y1 - y0)
11.         y ← ymax
12.     else if out_out & BOTTOM then ...
13.     else if out_out & RIGHT then ...
14.     else if out_out & LEFT then ...
15.     if out_out == out0 then
16.         (x0, y0) ← (x, y)
17.         out0 ← ComputeOutCode(x0, y0)
18.     else
19.         (x1, y1) ← (x, y)
20.         out1 ← ComputeOutCode(x1, y1)
```

---

#### 2.1.5 二维平移变换矩阵（齐次坐标）

**为什么要使用齐次坐标？**

在二维平面中，平移变换 (x', y') = (x + dx, y + dy) 无法用 2×2 矩阵表示（因为平移不是线性变换，不满足 T(0) = 0）。通过引入齐次坐标，将二维点 (x, y) 扩展为 (x, y, 1)，使用 3×3 矩阵统一表示平移、旋转、缩放等所有二维仿射变换。

**平移矩阵**

```
        [1  0  dx]
T(dx,dy)=[0  1  dy]
        [0  0  1 ]
```

变换公式：

```
[x']   [1  0  dx] [x]
[y'] = [0  1  dy] [y]
[1 ]   [0  0  1 ] [1]
```

即：x' = x + dx，y' = y + dy。

**复合变换**

多个变换通过矩阵乘法复合（注意不满足交换律，从右到左应用）：

```
M_composite = T(dx₂, dy₂) × R(θ) × T(dx₁, dy₁)
```

先平移 (dx₁, dy₁)，再旋转 θ，最后平移 (dx₂, dy₂)。

在本项目中，每帧对每个实体的所有顶点应用平移矩阵来实现运动：

```python
trans = translation_matrix(vx * dt, vy * dt)
new_position = transform_point(current_position, trans)
```

对于爆炸粒子，还结合了旋转矩阵：

```python
rot = rotation_matrix(angle)
trans = translation_matrix(x, y)
world_verts = transform_vertices(
    transform_vertices(local_verts, rot), trans
)
```

---

#### 2.1.6 AABB 矩形包围盒碰撞检测

**算法原理**

轴对齐包围盒（Axis-Aligned Bounding Box, AABB）碰撞检测是最简单高效的碰撞检测方法。两个 AABB 相交的充要条件是：它们在 x 轴和 y 轴上的投影区间同时重叠。

**判定条件**

设矩形 A = (A_minX, A_minY, A_maxX, A_maxY)，矩形 B 同理。

A 和 B 不相交的条件（满足任一即不相交）：

- A_maxX < B_minX（A 在 B 的左边）
- B_maxX < A_minX（A 在 B 的右边）
- A_maxY < B_minY（A 在 B 的上方）
- B_maxY < A_minY（A 在 B 的下方）

取反得到相交条件（所有条件必须同时满足）：

```
max(A_minX, B_minX) < min(A_maxX, B_maxX)   // x 轴投影重叠
max(A_minY, B_minY) < min(A_maxY, B_maxY)   // y 轴投影重叠
```

**在本项目中的应用**

每个实体（玩家、敌机、子弹）都有 `get_aabb()` 方法返回其包围盒。游戏主循环每帧检查：

1. 每颗活跃子弹 vs 每架活跃敌机 → 命中则双方消失 + 爆炸特效 + 得分 +10
2. 每架活跃敌机 vs 玩家 → 相撞则敌机消失 + 爆炸特效 + 玩家掉血

---

#### 2.1.7 双缓冲技术

**原理**

单缓冲绘制时，像素逐个写入显示缓冲区，人眼能看到绘制过程中的不完整画面（闪烁、撕裂）。双缓冲技术使用两个缓冲区：

- **后台缓冲区（Back Buffer）**：所有绘制操作在此完成
- **前台缓冲区（Front Buffer）**：当前正在显示的缓冲区

当后台绘制完成后，通过一次 `flip()` 操作交换前后缓冲区，整个过程在垂直回扫期间完成，人眼看到的是完整的画面。

**Pygame 中的实现**

```python
# 所有绘制操作发生在 screen（即后台缓冲区）
game.draw()
# 一次性交换前后缓冲区
pygame.display.flip()
```

Pygame 默认使用硬件双缓冲（通过 `pygame.display.set_mode()` 自动开启），配合 `flip()` 即可消除画面闪烁。

---

### 2.2 难点问题与解决方案

#### 难点 1：扫描线填充算法的浮点数精度与效率

**问题描述**：扫描线填充中，边的 x 坐标随扫描线递增而累加 `dx/dy`。当多边形的边很长时（如屏幕对角线），浮点数累加会产生累积误差，导致填充像素偏移。此外，需处理水平边、顶点交点的"计数奇偶性"问题。

**解决方案**：
- 在 `fill_polygon()` 中跳过水平边（水平边不会产生交点变化）
- 使用"下闭上开"策略：边的 y_max 在移除时使用 `>` 而非 `>=`，避免顶点被重复计数
- 对每条边独立维护其 x 累加值，不依赖全局浮点状态
- 对扫描线的 x_left 和 x_right 使用 `int()` 截断，保证填充位置正确

#### 难点 2：Bresenham 直线的通用化处理

**问题描述**：Bresenham 初始公式仅适用于斜率在 [0, 1] 之间且起点在左侧的简单情况。游戏中需要处理任意方向、任意斜率的线段（机翼斜边、机身棱线、HUD 边框等）。

**解决方案**：
- 引入 `steep` 标志：当 |Δy| > |Δx| 时交换 x 和 y 的角色，绘制后映射回原始坐标系
- 引入 `sx` 和 `sy` 符号变量：根据起点和终点的相对位置确定步进方向（±1）
- 所有计算使用整数运算，确保无浮点误差且运行高效

#### 难点 3：粒子爆炸特效中的矩阵复合变换

**问题描述**：爆炸粒子需要同时进行旋转（绕自身中心）和平移（沿飞散方向运动）。两次独立变换的复合顺序至关重要——如果先平移再旋转，粒子将绕屏幕原点旋转而非自身中心。

**解决方案**：
- 正确顺序：先对局部顶点应用旋转矩阵（绕原点 = 粒子自身中心），再对结果应用平移矩阵
- 使用 `matrix_multiply` 组合变换矩阵时，从右到左依次应用：`M_final = M_trans × M_rot`
- 每帧重新计算变换矩阵，避免累积误差
- 通过 lifetime/max_lifetime 比值调整颜色亮度，实现粒子渐隐效果

### 2.3 实际开发中的 BUG 定位与修正

本节记录开发调试过程中遇到的三个重要 BUG 及其根因分析，体现了底层图形学算法实现中容易被忽视的细节陷阱。

---

#### BUG 1：Bresenham 直线 steep 分支坐标镜像（幽灵爆炸）

**现象**：击落敌机时，除了在敌机位置出现正常的粒子爆炸特效外，屏幕另一处空白区域也出现了同样的粒子碎片。视觉效果上像是"一次爆炸裂成了两半"。

**根因分析**：问题出在 `draw_line()` 函数对陡峭线段（|Δy| > |Δx|，即 `steep = True` 分支）的处理上。

Bresenham 算法的标准做法是：当线段陡峭时，将 x 和 y 的角色互换，在算法内部将陡峭线当作平缓线处理，绘制时将坐标再映射回真实屏幕坐标。关键之处在于：**在 steep 模式下，`cur_x` 追踪的是真实 X 坐标（作为算法的副轴 / 条件递增轴），`cur_y` 追踪的是真实 Y 坐标（作为算法的主轴 / 每步递增轴）**。

原代码在绘制时写成了：

```python
if steep:
    put_pixel(surface, cur_y, cur_x, color)  # BUG：写反了
else:
    put_pixel(surface, cur_x, cur_y, color)
```

`put_pixel(surface, cur_y, cur_x)` 等价于画在 `(真实Y, 真实X)` —— 将像素画在了沿对角线 y=x 镜像翻转的位置上。

粒子爆炸特效（`Particle.draw()`）生成的多条随机线段中，**平缓线段被画在了正确位置（敌机处），而陡峭线段被画在了屏幕对角镜像位置（那个"空白处"）**，造成一次爆炸在视觉上裂成两半。同样，这个 BUG 也导致几何血条的白色边框在某些斜率下变形为乱码线条。

**修正方法**：去掉 `steep` 判断，统一使用 `put_pixel(surface, cur_x, cur_y, color)`：

```python
# 修正后：无论 steep 与否，(cur_x, cur_y) 始终对应真实屏幕坐标
put_pixel(surface, cur_x, cur_y, color)
```

**教训**：在实现图形学算法时，变量名（`cur_x`、`cur_y`）必须在所有代码路径中保持一致的语义映射。添加 `steep` 分支时，`cur_x` 的"物理含义"已经改变（从主轴变为副轴），但绘制坐标的映射也必须相应调整——始终以物理含义为准，而非变量名。

---

#### BUG 2：星空背景左侧垂直白线（`id(star)` 内存地址谐振）

**现象**：游戏画面最左侧边缘有一条持续可见的垂直白线/灰线，贯穿整个屏幕高度。

**根因分析**：问题出在 `draw_star_field()` 函数中星星回绕（wrap-around）时的 X 坐标重置逻辑：

```python
# 原代码
star['x'] = int(pygame.time.get_ticks() * 0.3 + id(star)) % screen_width
```

在 CPython（64 位）中，循环内依次创建的字典（星星实体）在堆内存中是连续分配的，每个 `dict` 对象的大小固定（如 240 字节），因此相邻星星的 `id(star)` 差值恒定（如恰好为 240）。

`screen_width = 800` 与 240 有最大公约数 GCD(800, 240) = 80。这意味着 `id(star) % 800` 的值每 10 颗星完成一次循环（240 × 10 = 2400 = 3 × 800）。对于 120 颗星，共有 12 个完整周期。在每个 10 星周期中，恰好有 **1 颗星的 X 坐标落在 0 上**（因为 240 × 某整数 mod 800 = 0）。

因此 **约 12 颗星同时被"卡死"在 x = 0 位置**，持续下落，在视觉上形成一条明显的垂直白线。这是一种由 Python 对象内存分配策略和模运算周期共同导致的"伪随机谐振"现象。

**修正方法**：用真正的随机数替代基于 `id(star)` 的伪随机计算：

```python
# 修正后
import random
star['x'] = random.randint(0, screen_width - 1)
```

**教训**：`id(obj)` 返回的是内存地址，不应被当作随机数种子使用。在 CPython 中，连续创建的同类对象往往具有规律性极强的 ID 分布，与取模运算结合容易产生意外聚集效应。

---

#### BUG 3：欢迎/结束界面文字乱码（线段拼凑字符可读性差）

**现象**：欢迎界面和游戏结束界面上的英文提示文字显示为无法辨认的乱码线条。

**根因分析**：最初的文字渲染方案是用 `draw_line()` 手工绘制每个字符的"简笔线段"（如 A 用两条斜线加一条横线、B 用一条竖线加两条弧线等）。在字符尺寸仅为 4~6 像素时，单像素宽的 Bresenham 线段无法形成可辨认的字母形状——线条之间缺乏足够的像素填充，视觉上退化为无意义的散乱线段。

本质上，线段拼凑文字对于大尺寸（20+ 像素高）展示是可行的，但在 HUD 和提示文字所需的小尺寸（10~20 像素高）下，缺少了构成可读字母所需的关键信息——**像素级填充**。

**修正方法**：实现了一个 5×7 位图字体系统（`draw_bitmap_text()`）：

- 每个字符定义在 5 列 × 7 行的像素网格上（每行编码为一个 5 位整数）
- 每个"开"像素被放大为 `scale × scale` 的实际屏幕像素块
- 全部通过 `put_pixel()` 逐像素绘制

```python
# 5×7 位图字体示例：字母 'A'
_BITMAP_FONT_5X7['A'] = [
    0b01110,  #   ***
    0b10001,  #  *   *
    0b10001,  #  *   *
    0b11111,  #  *****
    0b10001,  #  *   *
    0b10001,  #  *   *
    0b10001,  #  *   *
]
```

这套位图字体覆盖 A-Z、0-9 和基本标点共 40 个字形，在 `scale = 2~3` 时清晰可读，且不依赖任何外部字体文件或 Pygame 字体 API。

**教训**：在纯 PutPixel 约束下渲染文字时，位图字体比矢量线段拼凑更适合小尺寸场景。5×7 是经典的嵌入式系统字体尺寸，恰好平衡了可读性和像素开销。

---

## 3. 程序核心源代码和设计说明

### 3.1 整体架构

项目采用**五模块分层架构**，严格遵循模块化设计原则：

```
┌─────────────────────────────────────────────┐
│                   main.py                    │  ← 入口层
│         初始化 Pygame，启动 Game.run()        │
├─────────────────────────────────────────────┤
│                   game.py                    │  ← 控制层
│   Game 类：状态机、事件分发、碰撞检测、主循环  │
├──────────────────┬──────────────────────────┤
│   entities.py    │     graphics.py          │  ← 逻辑层
│ Player / Enemy / │  Bresenham 直线           │
│ Bullet / Particle│  中点圆 / 扫描线填充       │
│                  │  Cohen-Sutherland         │
│                  │  星空 / 血条 / 数码管       │
├──────────────────┴──────────────────────────┤
│              transform.py                    │  ← 数学层
│   3×3 齐次矩阵：平移 / 旋转 / 缩放 / 乘法     │
└─────────────────────────────────────────────┘
```

### 3.2 各模块核心函数说明

#### graphics.py — 图形学算法库

| 函数 | 算法 | 主要功能 |
|------|------|----------|
| `put_pixel(surface, x, y, color)` | 直接封装 | **唯一允许调用的底层 API**。所有图形绘制的终点。包含 surface 类型检查、颜色格式校验、屏幕边界检查 |
| `draw_line(surface, x0, y0, x1, y1, color)` | Bresenham 直线 | 通用任意斜率直线绘制，用于机翼边框、HUD 线条、文字绘制等 |
| `draw_circle(surface, cx, cy, r, color, fill)` | 中点圆算法 | 圆形/实心圆绘制，用于子弹、发动机喷口 |
| `fill_polygon(surface, vertices, color)` | 扫描线填充 | 多边形内部填充（有序边表算法），用于飞机机身、机翼 |
| `draw_polygon(surface, vertices, color)` | Bresenham 直线 | 多边形边框绘制 |
| `clip_line(...)` | Cohen-Sutherland | 线段矩形裁剪，返回裁剪后线段或 None |
| `is_outside_screen(...)` | Cohen-Sutherland 编码 | 判断物体包围盒是否完全超出屏幕 |
| `draw_star_field(surface, stars, w, h)` | PutPixel | 动态滚动星空背景（每颗星为 1 像素） |
| `draw_health_bar(surface, x, y, w, h, ratio, color)` | 多边形 + 填充 | HUD 血条（外框 + 内部填充矩形） |
| `draw_score_text(surface, x, y, score, ...)` | 七段数码管 | 纯几何线段绘制的数字显示 |

#### transform.py — 矩阵数学库

| 函数 | 说明 |
|------|------|
| `identity_matrix()` | 返回 3×3 单位矩阵 |
| `translation_matrix(dx, dy)` | 返回平移变换矩阵 |
| `rotation_matrix(angle)` | 返回旋转变换矩阵（弧度） |
| `scale_matrix(sx, sy)` | 返回缩放变换矩阵 |
| `matrix_multiply(a, b)` | 3×3 矩阵乘法 |
| `transform_point(point, matrix)` | 单点齐次坐标变换 |
| `transform_vertices(vertices, matrix)` | 批量顶点变换 |

#### entities.py — 游戏实体

| 类 | 说明 | 关键方法 |
|----|------|----------|
| `Player` | 玩家飞机（三角形机身 + 矩形机翼 + 圆形喷口） | `update()`, `draw()`, `shoot()`, `get_aabb()` |
| `Enemy` | 敌机（倒三角机身 + 矩形机翼 + 圆形喷口） | `update()`, `draw()`, `get_aabb()` |
| `Bullet` | 子弹（填充小圆） | `update()`, `draw()`, `get_aabb()` |
| `Particle` | 爆炸粒子（旋转几何碎片） | `update()`, `draw()`, `get_aabb()` |

#### game.py — 游戏控制流

| 方法 | 说明 |
|------|------|
| `run()` | 主循环：事件 → 更新 → 绘制 → `pygame.display.flip()` |
| `handle_event(event)` | 键盘事件分发（状态机路由） |
| `update(dt)` | 游戏逻辑更新（实体更新、敌机生成、碰撞检测、清理） |
| `draw()` | 按状态分发绘制（welcome / playing / game_over） |
| `_check_collisions()` | AABB 碰撞检测（子弹 vs 敌机、玩家 vs 敌机） |
| `_cleanup_offscreen_entities()` | Cohen-Sutherland 边界裁剪与实体清理 |
| `aabb_overlap(a, b)` | 静态方法：判断两个 AABB 重叠 |

### 3.3 特殊的 Pygame API 使用说明

本项目中允许使用的 Pygame API（不违反"仅使用 PutPixel"约束）：

| API | 用途 |
|-----|------|
| `pygame.init()` | 初始化 Pygame 引擎 |
| `pygame.display.set_mode(w, h)` | 创建窗口（自动开启双缓冲） |
| `pygame.display.set_caption(title)` | 设置窗口标题 |
| `pygame.display.flip()` | 双缓冲翻转（前后缓冲区交换） |
| `pygame.event.get()` / `pygame.event.Event` | 事件循环和事件类型检测 |
| `pygame.QUIT` / `pygame.KEYDOWN` / `pygame.KEYUP` | 事件类型常量 |
| `pygame.K_*` | 键盘按键常量（WASD、空格、回车、方向键） |
| `pygame.Surface` | 窗口表面对象 |
| `surface.set_at((x, y), color)` | **唯一的绘制函数** = PutPixel |
| `surface.get_size()` | 获取表面宽高（用于边界检查） |
| `surface.fill(color)` | 清空整个缓冲区为指定颜色 |
| `pygame.time.Clock` / `clock.tick(fps)` | 帧率控制和 delta time 计算 |
| `pygame.time.get_ticks()` | 获取系统运行毫秒数（用于动画计时） |

---

## 4. 软件使用说明

### 4.1 启动游戏

```bash
# 激活虚拟环境（如果尚未激活）
venv\Scripts\activate

# 运行游戏
python main.py
```

![alt text](imgs/image-3.png)

### 4.2 欢迎界面

启动后首先进入**欢迎界面**，显示：
- 一架装饰性大型飞机图形（纯几何线条绘制）
- 游戏标题 "AIRCRAFT BATTLE"
- "PRESS ENTER TO START" 提示文字
- 动态星空背景

按下 **回车键（Enter）** 开始游戏。

![alt text](imgs/image-4.png)

### 4.3 游戏操作

| 按键 | 功能 |
|------|------|
| **W** 或 **↑** | 飞机向上移动 |
| **S** 或 **↓** | 飞机向下移动 |
| **A** 或 **←** | 飞机向左移动 |
| **D** 或 **→** | 飞机向右移动 |
| **空格键** | 发射子弹（按住可连射，最大射速 4 发/秒） |

### 4.4 游戏界面 HUD

- **左上角**：血条（绿色 → 黄色 → 红色渐变，纯几何矩形绘制）
- **右上角**：当前得分（七段数码管风格数字显示）

![alt text](imgs/image-5.png)

### 4.5 游戏机制

- 敌机从屏幕上方随机位置生成并向下飞行，速度递增
- 子弹击中敌机：+10 分，敌机爆炸（几何碎片飞散粒子特效）
- 敌机撞击玩家：玩家掉 1 点生命值，敌机爆炸
- 玩家生命值耗尽（血量 = 0）：游戏结束

### 4.6 游戏结束界面

显示：
- "GAME OVER" 标题
- 最终得分
- "PRESS ENTER TO RESTART" 重新开始提示

按 **回车键（Enter）** 重新开始游戏。

![alt text](imgs/image-7.png)

### 4.7 视觉效果说明

- **星空背景**：120 颗随机亮度和速度的像素点持续下落，模拟深空场景
- **粒子爆炸**：敌机/玩家被击中时生成 12~24 个随机颜色几何碎片，应用旋转矩阵 + 平移矩阵实现飞散和旋转动画，根据生命期渐隐消失
- **血条颜色变化**：HP > 50% 绿色 → 25~50% 黄色 → < 25% 红色

|![alt text](imgs/image-6.png)|![alt text](imgs/image-9.png)|![alt text](imgs/image-8.png)|
|---|---|---|

## 5. 程序的优缺点与反思

### 5.1 优点

1. **纯底层算法实现**：所有几何图形的绘制完全基于 PutPixel（`Surface.set_at()`），Bresenham 直线、中点圆、扫描线填充等算法均为手写实现，充分体现了对计算机图形学基本原理的深入理解和实践能力。

2. **零外部图片依赖**：游戏中的所有视觉元素（玩家飞机、敌机、子弹、爆炸粒子、星空背景、HUD 血条、七段数码管得分显示）均由图形学算法动态生成，无需任何外部图片素材。

3. **架构清晰、零全局变量**：五模块分层架构（入口层 → 控制层 → 逻辑层 → 数学层），所有游戏状态封装在类中，模块间依赖关系清晰，便于维护和扩展。

4. **防御式编程**：每个绘制函数入口均包含参数类型检查和屏幕边界检查，防止越界写入导致程序崩溃。

5. **视觉效果丰富**：动态星空背景（PutPixel 逐点绘制）、矩阵旋转粒子爆炸特效（齐次坐标复合变换）、渐变色血条、七段数码管得分显示。

6. **完整的游戏体验**：欢迎界面 → 游戏进行 → 游戏结束 → 重新开始，状态机完整，用户交互友好。

### 5.2 缺点

1. **性能开销**：所有绘制通过 Python 循环逐像素调用 `set_at()` 完成，而非 C 级别批量填充。在填充大面积多边形（如清屏后的星空、大型飞机机身）时，像素级操作的开销远高于 Pygame 内置的 `pygame.draw.rect()` 等高级函数。当前 60 FPS 在 800×600 分辨率下可维持流畅，但在更高分辨率或更多实体时可能出现帧率下降。

2. **可维护性**：手写图形学算法虽然体现了对原理的理解，但在实际工程中不如调用成熟图形库来得可靠和高效。扫描线填充的边表管理、Cohen-Sutherland 的边界情况处理等都容易产生难以调试的边界 bug。

3. **文字显示简陋**：完全拒绝使用 Pygame 字体渲染 API（`pygame.font`），导致文字只能通过几何线条手工绘制。当前只能显示大写英文字母和数字，不支持中文、小写字母和特殊符号。

4. **几何模型精度有限**：飞机和敌机的外形由简单的三角形 + 矩形 + 圆形组合构成，视觉效果较为抽象，无法与使用图片素材或矢量设计的游戏相比。

### 5.3 学习收获与反思

通过本次课程大作业，我对计算机图形学的核心算法有了从理论到实践的完整理解：

1. **Bresenham/Midpoint 算法的精妙之处**在于它们用纯整数运算解决了浮点运算的效率瓶颈——在 1960 年代计算机没有浮点运算单元（FPU）时，这是一个革命性的优化。亲手实现后才真正理解教科书中"用整数决策参数替代浮点误差累积"的含义。

2. **扫描线填充的边表数据结构**让我意识到图形学和数据结构（桶排序、链表、二分查找）的紧密联系。"有序边表"这个名字本身就提示了算法的数据结构选择——以 y 坐标为桶的 hash 表 + 按 x 排序的活化链表。

3. **齐次坐标矩阵的美感**：将平移（原本是非线性变换）统一到矩阵乘法的框架下，体现了数学抽象在工程应用中的巨大价值。这种"增加一个维度来简化问题"的思路在计算机科学中反复出现（3D 图形的 4×4 矩阵、仿射变换的投影几何等）。

4. **双缓冲技术的价值**：在实现过程中，有一段时间忘记调用 `flip()` 导致画面冻结，才直观感受到双缓冲的重要性——它不仅是消除闪烁，更是保证画面完整性和帧同步的关键机制。

5. **从 0 到 1 的工程能力**：在"禁止调用任何高级绘图函数"的极端约束下完成一个可玩的游戏，让我深刻体会到：只要理解底层原理，即使工具受限也能达成目标。这种能力在实际工程中同样重要——当依赖库不可用或需要极致性能优化时，理解底层是唯一的出路。

---

## 6. 参考文献

[1] Bresenham, J. E. "Algorithm for Computer Control of a Digital Plotter." *IBM Systems Journal*, vol. 4, no. 1, 1965, pp. 25-30.

[2] Foley, J. D., van Dam, A., Feiner, S. K., and Hughes, J. F. *Computer Graphics: Principles and Practice (3rd Edition)*. Addison-Wesley Professional, 2013.

[3] Hearn, D., and Baker, M. P. *Computer Graphics with OpenGL (4th Edition)*. Pearson, 2010.

[4] Pitteway, M. L. V. "Algorithm for Drawing Ellipses or Hyperbolae with a Digital Plotter." *The Computer Journal*, vol. 10, no. 3, 1967, pp. 282-289.

[5] Newman, W. M., and Sproull, R. F. *Principles of Interactive Computer Graphics (2nd Edition)*. McGraw-Hill, 1979.

[6] Rogers, D. F. *Procedural Elements for Computer Graphics (2nd Edition)*. McGraw-Hill, 1997.

[7] Shirley, P., and Marschner, S. *Fundamentals of Computer Graphics (4th Edition)*. A K Peters/CRC Press, 2015.

[8] Watt, A. *3D Computer Graphics (3rd Edition)*. Addison-Wesley, 1999.

[9] Pavlidis, T. *Algorithms for Graphics and Image Processing*. Computer Science Press, 1982.

[10] Sutherland, I. E., and Hodgman, G. W. "Reentrant Polygon Clipping." *Communications of the ACM*, vol. 17, no. 1, 1974, pp. 32-42.

---
