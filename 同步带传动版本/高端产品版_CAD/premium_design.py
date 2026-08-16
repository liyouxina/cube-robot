"""
Cube Robot Premium Enclosure — Parametric CAD (CadQuery)

产品定位：桌面级高端科技摆件 / 商用展示机
外观语言：大底座 + 全封闭侧壳 + 中央展示舱 + 隐藏线束

用法:
  python3 premium_design.py          # 导出 STEP/STL 到 ./output/
  python3 premium_design.py --preview  # 需要 cq-editor 或 OCP 可视化

内部机械：沿用同步带版核心件，通过适配板安装到本外壳。
"""

from __future__ import annotations

import os
import sys
import math

import cadquery as cq

# ── 设计参数（可按产品档位调整）────────────────────────────────
# 原版底座约 96×96 mm，本产品放大视觉占比
ORIGINAL_BASE = 96.0          # 原底座边长（安装参考）
ORIGINAL_BASE_H = 88.0

# 外廓 — 类似高端音响/游戏外设体量
FOOTPRINT_X = 360.0           # 总宽 mm
FOOTPRINT_Y = 300.0           # 总深 mm
BASE_HEIGHT = 42.0            # 底座主体高度
BASE_FILLET = 10.0            # 外圆角

# 中央机械安装岛（原底座落位区，可微调对齐孔位）
MOUNT_ISLAND_X = 120.0
MOUNT_ISLAND_Y = 120.0
MOUNT_POCKET_DEPTH = 6.0      # 原底座嵌入深度

# 侧翼电机仓（遮住外露电机）
MOTOR_POD_W = 78.0            # 单侧仓宽
MOTOR_POD_H = 95.0            # 仓高度（自底座顶面）
MOTOR_POD_DEPTH = 72.0

# 展示舱（魔方可视区域）
SHOWCASE_R = 52.0             # 外环半径
SHOWCASE_RING_W = 8.0         # LED 环槽宽度
SHOWCASE_RING_D = 4.0
ACRYLIC_THICK = 5.0
ACRYLIC_INNER_R = 44.0        # 内开口，容纳魔方 + 双臂夹爪（比赛需可见）

# 双臂二指夹爪 — 比赛规则：双手臂 + 二指/五指，手臂固定、腕部可转
# 与同步带版核心件一致：左右各 1 旋转臂 + 2 手指
ARM_MOTOR_X = 42.0            # 旋转臂轴心 X（相对中心，对应原 96mm 底座）
ARM_AXIS_Z = BASE_HEIGHT + 52.0
ARM_BODY_R = 13.5             # 旋转臂外径
ARM_BODY_LEN = 24.0           # 沿旋转轴（Y）长度
FINGER_LEN = 26.0             # 手指有效长度
FINGER_W = 7.5
FINGER_T = 3.8
FINGER_GAP = 34.0             # 二指间距（夹持 57mm 标准魔方）
CUBE_SIZE = 57.0              # 标准三阶魔方边长

# 摄像头塔 — 内置走线，取消裸 PCB+铁棍
CAM_TOWER_X = 28.0
CAM_TOWER_Y = 28.0
CAM_TOWER_H = 118.0
CAM_TOWER_OFFSET_Y = 95.0     # 相对中心向后

# 脚垫
FOOT_D = 42.0
FOOT_H = 6.0

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def _fillet_safe(obj, radius: float):
    try:
        return obj.edges("|Z").fillet(radius)
    except Exception:
        try:
            return obj.fillet(radius)
        except Exception:
            return obj


def make_base_shell() -> cq.Workplane:
    """主底座：大平台 + 中央安装岛 + 四脚"""
    wp = cq.Workplane("XY")

    # 主体
    body = (
        wp.box(FOOTPRINT_X, FOOTPRINT_Y, BASE_HEIGHT, centered=(True, True, False))
        .faces(">Z")
        .workplane()
    )

    # 中央安装凹台（原 96 底座落位，略留公差）
    body = (
        body.rect(MOUNT_ISLAND_X, MOUNT_ISLAND_Y)
        .cutBlind(-MOUNT_POCKET_DEPTH)
        .faces(">Z")
        .workplane()
        .rect(ORIGINAL_BASE - 0.4, ORIGINAL_BASE - 0.4)
        .cutBlind(-(MOUNT_POCKET_DEPTH + 2.0))
    )

    # 走线腔：底部留理线槽
    body = (
        body.faces("<Z")
        .workplane(offset=8)
        .rect(FOOTPRINT_X - 60, 18)
        .cutBlind(-6)
    )

    # 四脚垫凸台（尼龙脚杯安装位 M4）
    foot_positions = [
        (FOOTPRINT_X / 2 - 28, FOOTPRINT_Y / 2 - 28),
        (-FOOTPRINT_X / 2 + 28, FOOTPRINT_Y / 2 - 28),
        (FOOTPRINT_X / 2 - 28, -FOOTPRINT_Y / 2 + 28),
        (-FOOTPRINT_X / 2 + 28, -FOOTPRINT_Y / 2 + 28),
    ]
    for fx, fy in foot_positions:
        body = (
            body.faces("<Z")
            .workplane()
            .center(fx, fy)
            .circle(FOOT_D / 2)
            .extrude(-FOOT_H)
            .faces("<Z")
            .workplane()
            .center(fx, fy)
            .circle(2.2)  # M4 通孔
            .cutThruAll()
        )

    solid = body.val()
    solid = _fillet_safe(cq.Workplane().add(solid), BASE_FILLET).val()
    return cq.Workplane().add(solid)


def make_motor_pod(side: str = "left") -> cq.Workplane:
    """侧向电机装饰仓 — 包覆外露电机，顶部散热格栅"""
    sign = -1 if side == "left" else 1
    cx = sign * (FOOTPRINT_X / 2 - MOTOR_POD_W / 2 - 8)

    pod = (
        cq.Workplane("XY")
        .center(cx, 0)
        .box(MOTOR_POD_W, MOTOR_POD_DEPTH, MOTOR_POD_H, centered=(True, True, False))
        .translate((0, 0, BASE_HEIGHT))
    )

    # 内侧开口（对应电机位置，留维修口）
    pod = (
        pod.faces(">X" if side == "left" else "<X")
        .workplane()
        .rect(MOTOR_POD_W - 16, MOTOR_POD_DEPTH - 20)
        .cutBlind(-(MOTOR_POD_H - 18))
    )

    # 顶面散热缝（装饰）
    for i in range(5):
        pod = (
            pod.faces(">Z")
            .workplane()
            .center(0, -MOTOR_POD_DEPTH / 2 + 12 + i * 10)
            .rect(MOTOR_POD_W - 24, 2.5)
            .cutBlind(-3)
        )

    # 侧面徽标凹面（可贴金属 logo）
    pod = (
        pod.faces(">Y" if side == "left" else "<Y")
        .workplane()
        .center(0, MOTOR_POD_H / 2 - 20)
        .rect(36, 12)
        .cutBlind(-0.8)
    )

    return pod


def make_showcase_frame() -> cq.Workplane:
    """中央展示环：亚克力压圈 + LED 槽"""
    z0 = BASE_HEIGHT + MOTOR_POD_H - 25

    outer = cq.Workplane("XY").circle(SHOWCASE_R).extrude(SHOWCASE_RING_W)
    inner = cq.Workplane("XY").circle(ACRYLIC_INNER_R).extrude(SHOWCASE_RING_W + 2)
    ring = outer.cut(inner).translate((0, 0, z0))

    # LED 槽（360° 灯带）
    ring = (
        ring.faces(">Z")
        .workplane()
        .circle(SHOWCASE_R - 2)
        .circle(SHOWCASE_R - 2 - SHOWCASE_RING_D)
        .cutBlind(-2.2)
    )

    # 亚克力压片安装耳 ×4
    for angle in [45, 135, 225, 315]:
        rad = math.radians(angle)
        ex = (SHOWCASE_R - 4) * math.cos(rad)
        ey = (SHOWCASE_R - 4) * math.sin(rad)
        ring = (
            ring.faces(">Z")
            .workplane()
            .center(ex, ey)
            .circle(1.6)  # M3
            .cutBlind(-SHOWCASE_RING_W)
        )

    return ring


def make_acrylic_window() -> cq.Workplane:
    """5mm 透明亚克力展示窗（供应商按此加工圆片/环）"""
    outer = cq.Workplane("XY").circle(SHOWCASE_R - 1).extrude(ACRYLIC_THICK)
    inner = cq.Workplane("XY").circle(ACRYLIC_INNER_R + 0.3).extrude(ACRYLIC_THICK + 1)
    return outer.cut(inner)


def make_camera_tower() -> cq.Workplane:
    """一体化摄像头塔 — 替代裸立柱+飞线"""
    z0 = BASE_HEIGHT
    tower = (
        cq.Workplane("XY")
        .center(0, CAM_TOWER_OFFSET_Y)
        .box(CAM_TOWER_X, CAM_TOWER_Y, CAM_TOWER_H, centered=(True, True, False))
        .translate((0, 0, z0))
    )

    # 内腔走线
    tower = (
        tower.faces(">Z")
        .workplane()
        .center(0, CAM_TOWER_OFFSET_Y)
        .rect(CAM_TOWER_X - 8, CAM_TOWER_Y - 8)
        .cutBlind(-(CAM_TOWER_H - 12))
    )

    # 顶部摄像头孔（ESP32-CAM 常见镜座）
    tower = (
        tower.faces(">Z")
        .workplane()
        .center(0, CAM_TOWER_OFFSET_Y)
        .circle(6.5)
        .cutBlind(-8)
    )

    # 前窗（补光/镜头视窗）
    tower = (
        tower.faces("<Y")
        .workplane()
        .center(0, CAM_TOWER_H - 35)
        .rect(14, 14)
        .cutBlind(-4)
    )

    return _fillet_safe(tower, 3.0)


def make_front_panel() -> cq.Workplane:
    """前面板 — 斜面 + 状态灯带槽"""
    panel = (
        cq.Workplane("XY")
        .box(FOOTPRINT_X - 40, 6, 36, centered=(True, True, False))
        .translate((0, -FOOTPRINT_Y / 2 + 3, BASE_HEIGHT + 8))
    )
    panel = panel.rotateAboutCenter((1, 0, 0), -12)

    # 灯带槽
    panel = (
        panel.faces(">Z")
        .workplane()
        .center(0, 20)
        .rect(FOOTPRINT_X - 120, 3)
        .cutBlind(-2)
    )
    return panel


def make_rotating_arm(side: str = "left") -> cq.Workplane:
    """旋转臂主体 — 左右各 1，绕 Y 轴旋转（比赛：手臂固定、腕部可转）"""
    sign = -1 if side == "left" else 1
    cx = sign * ARM_MOTOR_X

    arm = (
        cq.Workplane("XY")
        .center(cx, 0)
        .circle(ARM_BODY_R)
        .extrude(ARM_BODY_LEN)
        .translate((0, -ARM_BODY_LEN / 2, ARM_AXIS_Z - ARM_BODY_R))
    )

    # 腕部关节示意（略凸出，便于外观识别）
    wrist = (
        cq.Workplane("XY")
        .center(cx + sign * ARM_BODY_R * 0.3, 0)
        .circle(ARM_BODY_R * 0.55)
        .extrude(ARM_BODY_LEN * 0.35)
        .translate((0, -ARM_BODY_LEN * 0.35 / 2, ARM_AXIS_Z - ARM_BODY_R * 0.4))
    )
    return arm.union(wrist)


def make_two_finger_gripper(side: str = "left") -> cq.Workplane:
    """二指夹爪 — 每臂 2 指，对应同步带版手指 + 齿条机构"""
    sign = -1 if side == "left" else 1
    cx = sign * ARM_MOTOR_X
    z0 = ARM_AXIS_Z - FINGER_T / 2

    gripper = cq.Workplane("XY")
    for fz in (-FINGER_GAP / 2, FINGER_GAP / 2):
        finger = (
            cq.Workplane("XY")
            .center(cx + sign * (ARM_BODY_R + FINGER_LEN / 2), fz)
            .box(FINGER_LEN, FINGER_W, FINGER_T, centered=(True, True, False))
            .translate((0, 0, z0))
        )
        # 指尖倒角（夹持面）
        try:
            finger = finger.faces(">X" if side == "left" else "<X").edges("|Z").chamfer(0.8)
        except Exception:
            pass
        gripper = gripper.union(finger) if gripper.val() else finger

    return gripper


def make_cube_placeholder() -> cq.Workplane:
    """标准三阶魔方占位（展示舱内，非交付加工件）"""
    z0 = ARM_AXIS_Z - CUBE_SIZE / 2
    cube = (
        cq.Workplane("XY")
        .box(CUBE_SIZE, CUBE_SIZE, CUBE_SIZE, centered=(True, True, False))
        .translate((0, 0, z0))
    )
    try:
        cube = cube.edges("|Z").fillet(2.5)
    except Exception:
        pass
    return cube


def make_adapter_plate() -> cq.Workplane:
    """机械适配板 — 与原底座同 footprint，孔位需 FreeCAD 里精对齐后替换"""
    plate = cq.Workplane("XY").box(ORIGINAL_BASE, ORIGINAL_BASE, 4, centered=(True, True, False))

    # 占位：四角 M3 安装孔（直径 3.2），实际孔位请对照原底座 FCStd 修正
    inset = ORIGINAL_BASE / 2 - 10
    for sx in (-1, 1):
        for sy in (-1, 1):
            plate = (
                plate.faces(">Z")
                .workplane()
                .center(sx * inset, sy * inset)
                .circle(1.6)
                .cutThruAll()
            )
    return plate


def export_part(name: str, wp: cq.Workplane, fmt=("step", "stl")):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    paths = []
    if "step" in fmt:
        p = os.path.join(OUTPUT_DIR, f"{name}.step")
        cq.exporters.export(wp, p)
        paths.append(p)
    if "stl" in fmt:
        p = os.path.join(OUTPUT_DIR, f"{name}.stl")
        cq.exporters.export(wp, p, tolerance=0.08, angularTolerance=0.08)
        paths.append(p)
    return paths


def build_assembly():
    parts = {
        "01_底座主平台": make_base_shell(),
        "02_电机仓_左": make_motor_pod("left"),
        "03_电机仓_右": make_motor_pod("right"),
        "04_展示环_LED槽": make_showcase_frame(),
        "05_亚克力展示窗": make_acrylic_window(),
        "06_摄像头塔": make_camera_tower(),
        "07_前面板": make_front_panel(),
        "08_机械适配板": make_adapter_plate(),
        "09_旋转臂_左": make_rotating_arm("left"),
        "10_旋转臂_右": make_rotating_arm("right"),
        "11_二指夹爪_左": make_two_finger_gripper("left"),
        "12_二指夹爪_右": make_two_finger_gripper("right"),
        "13_魔方占位": make_cube_placeholder(),
    }
    return parts


def main():
    parts = build_assembly()
    print("=== Cube Robot Premium CAD Export ===")
    for name, wp in parts.items():
        paths = export_part(name, wp)
        for p in paths:
            print(f"  ✓ {p}")

    # 合并可视化用装配（仅 STP compound 近似）
    try:
        assy = parts["01_底座主平台"]
        for k in [
            "02_电机仓_左", "03_电机仓_右", "04_展示环_LED槽",
            "06_摄像头塔", "07_前面板",
            "09_旋转臂_左", "10_旋转臂_右", "11_二指夹爪_左", "12_二指夹爪_右",
            "13_魔方占位",
        ]:
            assy = assy.union(parts[k])
        export_part("00_外观装配_近似", assy, fmt=("step",))
    except Exception as e:
        print(f"  (装配合并跳过: {e})")

    print(f"\n外廓尺寸: {FOOTPRINT_X} × {FOOTPRINT_Y} × ~{BASE_HEIGHT + MOTOR_POD_H} mm")
    print(f"输出目录: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
