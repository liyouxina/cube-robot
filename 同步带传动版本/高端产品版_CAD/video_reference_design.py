"""
Video Reference Style — 按实物原型建模

实物机构（见用户照片）:
  - 方形铝底座，左右各 1 个黑色 42 步进电机（对面布置）
  - 电机轴沿 Y 轴（水平前后），旋转臂在 XZ 平面内旋转
  - 两臂休息位约 45° 斜向上，在中心形成 V 形承托
  - 魔方放在两臂/夹爪上面，夹持 L/R 对面，符合重力与力矩

保留展示外壳: 大台子 + 右侧 LED 灯架
"""

from __future__ import annotations
import os
import math
import cadquery as cq

FRAME_X = 420.0
FRAME_Y = 360.0
FRAME_H = 45.0
PROFILE = 40.0
TOP_PLATE_T = 8.0
TOP_PLATE_MARGIN = 12.0

TOWER_X = 40.0
TOWER_Y = 40.0
TOWER_H = 280.0
TOWER_OFFSET_X = FRAME_X / 2 - PROFILE - 20
TOWER_OFFSET_Y = -FRAME_Y / 2 + PROFILE + 30
LED_SIZE = 55.0
LED_T = 12.0
TOP_SHELF_X = 180.0
TOP_SHELF_Y = 120.0
TOP_SHELF_T = 8.0

# 核心机械岛（对应原 96mm 底座上的双臂）
MECH_BASE = 96.0
MOTOR_BODY = 42.0
MOTOR_H = 48.0
ARM_LEN = 38.0
ARM_W = 10.0
ARM_T = 8.0
FINGER_LEN = 18.0
FINGER_W = 8.0
FINGER_T = 4.0
REST_ANGLE = 45.0          # 相对水平面，休息位斜向上
CUBE_SIZE = 57.0

Z_PLATE = FRAME_H + TOP_PLATE_T
Z_PIVOT = Z_PLATE + 22.0   # 旋转轴高度（电机轴心）

OUTPUT = os.path.join(os.path.dirname(__file__), "output_video_style")


def box_at(x, y, z, sx, sy, sz):
    return (
        cq.Workplane("XY")
        .center(x, y)
        .box(sx, sy, sz, centered=(True, True, False))
        .translate((0, 0, z))
    )


def make_alu_frame() -> cq.Workplane:
    z, t = 0, PROFILE
    fx, fy = FRAME_X, FRAME_Y
    parts = [
        box_at(0, fy / 2 - t / 2, z, fx, t, FRAME_H),
        box_at(0, -fy / 2 + t / 2, z, fx, t, FRAME_H),
        box_at(-fx / 2 + t / 2, 0, z, t, fy - 2 * t, FRAME_H),
        box_at(fx / 2 - t / 2, 0, z, t, fy - 2 * t, FRAME_H),
    ]
    frame = parts[0]
    for p in parts[1:]:
        frame = frame.union(p)
    for px, py in [
        (-fx / 2 + 25, -fy / 2 + 25),
        (fx / 2 - 25, -fy / 2 + 25),
        (-fx / 2 + 25, fy / 2 - 25),
        (fx / 2 - 25, fy / 2 - 25),
    ]:
        frame = (
            frame.faces("<Z").workplane().center(px, py).circle(10).extrude(-8)
            .faces("<Z").workplane().center(px, py).circle(2.2).cutThruAll()
        )
    return frame


def make_white_top_plate() -> cq.Workplane:
    sx = FRAME_X - 2 * TOP_PLATE_MARGIN
    sy = FRAME_Y - 2 * TOP_PLATE_MARGIN
    plate = box_at(0, 0, FRAME_H, sx, sy, TOP_PLATE_T)
    # 中央机械岛略凸（原底座落位）
    return plate.union(
        box_at(0, 0, Z_PLATE, MECH_BASE + 8, MECH_BASE + 8, 4)
    )


def make_led_tower() -> cq.Workplane:
    z0 = Z_PLATE
    tower = box_at(TOWER_OFFSET_X, TOWER_OFFSET_Y, z0, TOWER_X, TOWER_Y, TOWER_H)
    for h in [TOWER_H * 0.72, TOWER_H * 0.38]:
        tower = tower.union(
            box_at(TOWER_OFFSET_X - 35, TOWER_OFFSET_Y, z0 + h, LED_SIZE, LED_T, LED_SIZE)
        )
    return tower.union(
        box_at(TOWER_OFFSET_X, TOWER_OFFSET_Y, z0 + TOWER_H, TOWER_X + 8, TOWER_Y + 8, 6)
    )


def make_top_shelf() -> cq.Workplane:
    z0 = Z_PLATE + TOWER_H - TOP_SHELF_T
    cx = TOWER_OFFSET_X - TOP_SHELF_X / 2 + 30
    cy = TOWER_OFFSET_Y + TOP_SHELF_Y / 2 - 20
    return box_at(cx, cy, z0, TOP_SHELF_X, TOP_SHELF_Y, TOP_SHELF_T)


def _rotate_x(wp: cq.Workplane, pivot, deg: float) -> cq.Workplane:
    px, py, pz = pivot
    return wp.rotate((px, py, pz), (px, py + 1, pz), deg)


def make_arm_side(side: str) -> cq.Workplane:
    """
    单侧：侧板 + 黑色电机 + 旋转臂 + 二指
    旋转轴 // Y，臂在 XZ 平面内，休息位 +45°（左）/ -45°（右）斜向上
    """
    sign = -1 if side == "left" else 1
    mx = sign * (MECH_BASE / 2 - 4)
    my = 0.0
    pivot = (mx, my, Z_PIVOT)
    ang = REST_ANGLE if side == "left" else -REST_ANGLE

    # L 型侧板（铝）
    bracket = box_at(mx, my, Z_PLATE, 12, MECH_BASE * 0.7, 18)

    # 黑色 42 电机，轴沿 Y
    motor = (
        cq.Workplane("XZ")
        .center(mx, Z_PIVOT)
        .box(MOTOR_BODY, MOTOR_H, MOTOR_BODY, centered=(True, True, True))
        .translate((0, my, 0))
    )

    # 旋转臂：从轴心水平指向中心，再绕 Y 转 ang → 斜向上
    arm = (
        cq.Workplane("XY")
        .center(mx + sign * ARM_LEN / 2, my)
        .box(ARM_LEN, ARM_W, ARM_T, centered=(True, True, False))
        .translate((0, 0, Z_PIVOT - ARM_T / 2))
    )
    arm = _rotate_x(arm, pivot, ang)

    # 二指（在臂末端，夹持面大致竖直）
    tip_x = mx + sign * ARM_LEN * math.cos(math.radians(ang))
    tip_z = Z_PIVOT + ARM_LEN * math.sin(math.radians(ang))
    fingers = cq.Workplane("XY")
    for dz in (-10, 10):
        f = (
            cq.Workplane("XY")
            .center(tip_x, my + dz * 0.15)
            .box(FINGER_T, FINGER_W, FINGER_LEN, centered=(True, True, False))
            .translate((0, 0, tip_z - 4))
        )
        f = _rotate_x(f, (tip_x, my, tip_z), ang)
        fingers = fingers.union(f) if fingers.val() else f

    return bracket.union(motor).union(arm).union(fingers)


def _grip_contact_z() -> float:
    ang = math.radians(REST_ANGLE)
    mx = -(MECH_BASE / 2 - 4)
    tip_z = Z_PIVOT + ARM_LEN * math.sin(ang)
    return tip_z + FINGER_LEN * 0.5


def make_cube_placeholder() -> cq.Workplane:
    z0 = _grip_contact_z()
    return (
        cq.Workplane("XY")
        .box(CUBE_SIZE, CUBE_SIZE, CUBE_SIZE, centered=(True, True, False))
        .translate((0, 0, z0))
    )


def export(name, wp, formats=("step", "stl")):
    os.makedirs(OUTPUT, exist_ok=True)
    for fmt in formats:
        path = os.path.join(OUTPUT, f"{name}.{fmt}")
        cq.exporters.export(wp, path, tolerance=0.08, angularTolerance=0.08)
        print(f"  ✓ {path}")


def main():
    parts = {
        "V01_铝型材框架": make_alu_frame(),
        "V02_白色顶板": make_white_top_plate(),
        "V03_竖直灯架塔": make_led_tower(),
        "V04_顶部托板": make_top_shelf(),
        "V05_左臂_对面45度": make_arm_side("left"),
        "V06_右臂_对面45度": make_arm_side("right"),
        "V07_魔方占位": make_cube_placeholder(),
    }
    print("=== 实物原型机构 · 左右对面 · 轴//Y · 45° 承托 ===")
    for n, p in parts.items():
        export(n, p)
    try:
        assy = parts["V01_铝型材框架"]
        for k in list(parts.keys())[1:]:
            assy = assy.union(parts[k])
        export("V00_整机外观_实物机构", assy, ("step",))
    except Exception as e:
        print(f"装配: {e}")
    print(f"魔方底面 Z ≈ {_grip_contact_z():.1f} mm")


if __name__ == "__main__":
    main()
