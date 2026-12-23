#!/usr/bin/env python3
"""AP 法磁芯尺寸初选：由工况反推所需 Ae*Aw，并给出几何尺度参考。

不内置具体厂家磁芯尺寸表（避免数据过期或被误用），请按输出 AP 到 DMEGC /
Ferroxcube / TDK / 铂科等官方目录检索对应型号，再核对 Ae/Aw/MLT/Bs(T)/损耗曲线。
"""
import argparse
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    p = argparse.ArgumentParser(description="AP 法磁芯尺寸初选")
    sub = p.add_subparsers(dest="mode", required=True)

    pi = sub.add_parser("inductor", help="电感 AP 需求")
    pi.add_argument("--L", type=float, required=True, help="电感量 (H)")
    pi.add_argument("--Irms", type=float, required=True, help="有效值电流 (A)")
    pi.add_argument("--Ipeak", type=float, required=True, help="峰值电流 (A)")
    pi.add_argument("--Bmax", type=float, required=True, help="允许最大磁通密度 (T)")
    pi.add_argument("--Ku", type=float, default=0.40, help="窗口利用率")
    pi.add_argument("--J", type=float, default=5.0, help="电流密度目标 (A/mm^2)")

    pt = sub.add_parser("transformer", help="双绕组变压器 AP 需求（方波）")
    pt.add_argument("--VA", type=float, required=True, help="视在功率 (VA)")
    pt.add_argument("--f", type=float, required=True, help="开关频率 (Hz)")
    pt.add_argument("--dB", type=float, required=True, help="允许磁通摆幅 (T)")
    pt.add_argument("--Ku", type=float, default=0.35, help="窗口利用率")
    pt.add_argument("--J", type=float, default=4.0, help="电流密度目标 (A/mm^2)")

    a = p.parse_args()
    if a.Ku <= 0 or a.Ku > 1 or a.J <= 0:
        print("错误：Ku/J 必须为正且 Ku<=1")
        return 2

    if a.mode == "inductor":
        # AP[mm4] = 1e6 * L[H] * Ipeak * Irms / (Ku * J[A/mm2] * Bmax[T])
        ap = 1e6 * a.L * a.Ipeak * a.Irms / (a.Ku * a.J * a.Bmax)
        print("模式：电感 AP 初选")
        print(f"输入: L={a.L:.6g} H, Irms={a.Irms} A, Ipeak={a.Ipeak} A, "
              f"Bmax={a.Bmax} T, Ku={a.Ku}, J={a.J} A/mm2")
    else:
        # AP[mm4] = 2 * VA / (f * Ku * J[A/m2] * dB) * 1e12
        #         = 2 * VA * 1e6 / (f * Ku * J[A/mm2] * dB)
        ap = 2.0 * a.VA * 1e6 / (a.f * a.Ku * a.J * a.dB)
        print("模式：双绕组变压器 AP 初选（方波伏秒）")
        print(f"输入: VA={a.VA} VA, f={a.f:.6g} Hz, dB={a.dB} T, Ku={a.Ku}, J={a.J} A/mm2")

    side = math.sqrt(ap)
    print("-" * 62)
    print(f"所需 AP = Ae * Aw >= {ap:.0f} mm4  ({ap / 1e4:.2f} cm4)")
    print(f"等效方根尺寸 sqrt(AP) = {side:.1f} mm")
    print("选型参考：若 Ae ≈ Aw，则 Ae ≈ Aw ≈ %.1f mm2" % side)
    print("         若 Ae/Aw ≈ 2（常见 EE/ER 类），则 Ae ≈ %.1f mm2, Aw ≈ %.1f mm2"
          % (math.sqrt(2 * ap), math.sqrt(ap / 2)))
    print("-" * 62)
    print("下一步：到磁芯厂商官方目录按 AP 选型号，逐项核对 Ae/Aw/le/MLT、")
    print("        Bs@Tmax、损耗曲线、窗口实际绕法与外形尺寸，再运行 sizing 脚本精算。")
    print("验证状态：仅计算 | 不内置厂家尺寸库，避免数据过期造成误选")


if __name__ == "__main__":
    raise SystemExit(main())
