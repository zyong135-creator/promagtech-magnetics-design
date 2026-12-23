#!/usr/bin/env python3
"""功率电感初算：匝数、气隙、磁通密度、窗口、DCR、铜损与饱和裕度。

仅使用 Python 标准库。输出为初算参考，必须再按具体磁芯手册、热仿真与样机实测校核。
"""
import argparse
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MU0 = 4.0 * math.pi * 1e-7
RHO_CU_20 = 1.724e-8  # ohm*m
ALPHA_CU = 0.00393    # 1/degC


def skin_depth_mm(f_hz):
    return 66.0 / math.sqrt(f_hz)


def main():
    p = argparse.ArgumentParser(description="功率电感匝数/气隙/窗口/铜损初算")
    p.add_argument("--L", type=float, required=True, help="电感量 (H)")
    p.add_argument("--Irms", type=float, required=True, help="有效值电流 (A)")
    p.add_argument("--Ipeak", type=float, required=True, help="峰值电流，含瞬态 (A)")
    p.add_argument("--f", type=float, required=True, help="开关频率 (Hz)")
    p.add_argument("--Ae", type=float, required=True, help="磁芯有效截面积 (mm^2)")
    p.add_argument("--Aw", type=float, required=True, help="磁芯窗口面积 (mm^2)")
    p.add_argument("--Bmax", type=float, required=True, help="允许最大磁通密度 @最高温度 (T)")
    p.add_argument("--MLT", type=float, default=0.0, help="平均匝长 (mm)，缺省则按估算给出")
    p.add_argument("--Ku", type=float, default=0.40, help="窗口利用率 (0.3~0.5)")
    p.add_argument("--J", type=float, default=5.0, help="电流密度目标 (A/mm^2)")
    p.add_argument("--le", type=float, default=0.0, help="磁路长度 (mm)，用于修正气隙公式")
    p.add_argument("--mur", type=float, default=3000.0, help="相对磁导率，仅当 le 给出时使用")
    p.add_argument("--Tamb", type=float, default=85.0, help="最高环境温度 (degC)")
    p.add_argument("--dT", type=float, default=40.0, help="允许温升 (K)")
    p.add_argument("--gap-segments", type=int, default=1, help="气隙分段数，用于抑制边缘效应")
    a = p.parse_args()

    if a.Ipeak < a.Irms:
        print("错误：Ipeak 不能小于 Irms")
        return 2
    if a.Ku <= 0 or a.Ku > 1 or a.J <= 0 or a.Bmax <= 0:
        print("错误：Ku/J/Bmax 必须为正且 Ku<=1")
        return 2

    Ae_m2 = a.Ae * 1e-6
    Aw_m2 = a.Aw * 1e-6
    T_hot = a.Tamb + a.dT

    # 1) 匝数（按峰值电流与 Bmax）
    N_calc = a.L * a.Ipeak / (Ae_m2 * a.Bmax)
    N = max(1, math.ceil(N_calc))
    B_pk = a.L * a.Ipeak / (N * Ae_m2)
    B_ac = a.L * (a.Ipeak - a.Irms) / (N * Ae_m2)  # 仅供纹波参考

    # 2) 气隙（集中气隙近似；mu_r 远大于气隙等效磁导时第二项可忽略）
    lg_m = MU0 * N * N * Ae_m2 / a.L
    gap_note = "忽略磁芯磁阻 (le/mur 项未计)"
    if a.le > 0:
        core_term = (a.le * 1e-3) / a.mur
        lg_m = lg_m - core_term
        gap_note = "已扣除磁芯磁阻 le/mur"
    lg_mm = lg_m * 1e3
    if lg_mm <= 0:
        print("错误：计算气隙 <= 0，请检查 L/Ae/N/le/mur")
        return 2

    # 3) 窗口与铜截面
    A_cu_total = a.Ku * a.Aw  # mm^2
    A_cu_turn = A_cu_total / N
    J_actual = a.Irms / A_cu_turn
    # AP[mm4] = 1e6 * L[H] * Ipeak * Irms / (Ku * J[A/mm2] * Bmax[T])
    AP_req_mm4 = 1e6 * a.L * a.Ipeak * a.Irms / (a.Ku * a.J * a.Bmax)
    AP_actual = a.Ae * a.Aw

    # 4) MLT 与 DCR
    mlt_note = "使用用户给定的 MLT"
    if a.MLT > 0:
        MLT = a.MLT
    else:
        # 仅按窗口面积做粗略几何估算，必须换成品磁芯实测 MLT 重算
        MLT = 4.5 * math.sqrt(a.Aw) + 2.0 * math.sqrt(a.Ae)
        mlt_note = "按 sqrt(Aw)/sqrt(Ae) 粗估 MLT，必须用实际磁芯 MLT 重算"

    R20 = RHO_CU_20 * (N * MLT * 1e-3) / (A_cu_turn * 1e-6)
    R_hot = R20 * (1.0 + ALPHA_CU * (T_hot - 20.0))
    P_cu = a.Irms * a.Irms * R_hot

    print("=" * 62)
    print("功率电感初算结果 (仅计算，非实测)")
    print("=" * 62)
    print(f"输入: L={a.L:.6g} H, Irms={a.Irms:.4g} A, Ipeak={a.Ipeak:.4g} A, f={a.f:.6g} Hz")
    print(f"      Ae={a.Ae:.4g} mm2, Aw={a.Aw:.4g} mm2, Bmax={a.Bmax:.4g} T, Ku={a.Ku}, J={a.J} A/mm2")
    print(f"      Tamb={a.Tamb:.4g} C, dT={a.dT:.4g} K -> 热点估算 {T_hot:.4g} C")
    print("-" * 62)
    print(f"匝数 N               : {N}  (理论 {N_calc:.2f}，向上取整)")
    print(f"峰值磁通密度 B_pk    : {B_pk:.4f} T  (目标 <= {a.Bmax:.4f} T)")
    print(f"设定上限裕度 Bmax/B_pk: {a.Bmax / B_pk:.2f} x  (相对材料 Bs 的裕度需另按最高温度 Bs 核算)")
    print(f"气隙总长 lg          : {lg_mm:.4f} mm  ({gap_note})")
    print(f"气隙分段建议         : {a.gap_segments} 段 x {lg_mm / a.gap_segments:.4f} mm"
          + ("  [单段>1mm，建议分段以抑制边缘效应]" if lg_mm > 1.0 else ""))
    print(f"窗口铜总面积 Ku*Aw   : {A_cu_total:.2f} mm2")
    print(f"每匝铜截面积         : {A_cu_turn:.4f} mm2")
    print(f"实际电流密度 J_act   : {J_actual:.2f} A/mm2  (目标 {a.J} A/mm2)")
    print(f"AP 需求 / 实际 AP    : {AP_req_mm4:.0f} / {AP_actual:.0f} mm4"
          + ("  [窗口不足!]" if AP_actual < AP_req_mm4 else "  [满足]"))
    print(f"MLT                  : {MLT:.2f} mm  ({mlt_note})")
    print(f"DCR @20C             : {R20 * 1e3:.3f} mOhm")
    print(f"DCR @{T_hot:.0f}C          : {R_hot * 1e3:.3f} mOhm")
    print(f"铜损 P_cu @{T_hot:.0f}C     : {P_cu:.2f} W")
    print(f"集肤深度 @f          : {skin_depth_mm(a.f):.4f} mm (铜 20C)")
    print("-" * 62)
    warnings = []
    if B_pk > a.Bmax * 0.999:
        warnings.append("致命：B_pk 超上限，需加匝数或增大 Ae")
    if a.Bmax / B_pk < 1.2:
        warnings.append("一般：饱和裕度 < 1.2x，需核对 I_peak 瞬态与高温 Bs")
    if AP_actual < AP_req_mm4:
        warnings.append("致命：AP 不足，窗口装不下所需铜截面")
    if J_actual > a.J * 1.1:
        warnings.append("一般：实际电流密度高于目标，温升风险增大")
    if a.f > 50000 and skin_depth_mm(a.f) < 0.25:
        warnings.append("一般：高频下扁线/圆线需按集肤与邻近效应核算 R_ac")
    print("风险提示：" + ("；".join(warnings) if warnings else "初算未触发明显告警，仍需实测验证"))
    print("验证状态：仅计算 | 还需按磁芯手册核对 Ae/Aw/MLT/Bs(T)/损耗曲线，并打样实测 L/DCR/饱和/温升")
    print("=" * 62)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
