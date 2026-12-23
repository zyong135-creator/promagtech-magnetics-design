#!/usr/bin/env python3
"""平面变压器初算：伏秒积、匝数、匝比、窗口、铜损与 AP 需求。

适用于方波/双极性激励（LLC、DCX、DAB、正激等）的初步 sizing。
仅使用 Python 标准库。输出为初算参考，高频交流电阻、绝缘与温升需仿真/实测校核。
"""
import argparse
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RHO_CU_20 = 1.724e-8
ALPHA_CU = 0.00393


def skin_depth_mm(f_hz):
    return 66.0 / math.sqrt(f_hz)


def main():
    p = argparse.ArgumentParser(description="平面变压器伏秒积/匝数/窗口/铜损初算")
    p.add_argument("--Vin", type=float, required=True, help="原边施加电压 (V)，方波幅值或母线电压")
    p.add_argument("--Vout", type=float, required=True, help="目标输出电压 (V)")
    p.add_argument("--Pout", type=float, required=True, help="输出功率 (W)")
    p.add_argument("--f", type=float, required=True, help="开关频率 (Hz)")
    p.add_argument("--Ae", type=float, required=True, help="磁芯有效截面积 (mm^2)")
    p.add_argument("--Aw", type=float, required=True, help="磁芯窗口面积 (mm^2)")
    p.add_argument("--Bmax", type=float, required=True, help="允许最大磁通摆幅 dB (T)")
    p.add_argument("--duty", type=float, default=0.5, help="原边导通占空比 (0~0.5 用于单管正向伏秒)")
    p.add_argument("--Ku", type=float, default=0.35, help="窗口利用率，平面 PCB 绕组常取 0.25~0.4")
    p.add_argument("--J", type=float, default=4.0, help="电流密度目标 (A/mm^2)")
    p.add_argument("--MLT", type=float, default=0.0, help="原边平均匝长 (mm)，缺省粗估")
    p.add_argument("--Tamb", type=float, default=85.0, help="最高环境温度 (degC)")
    p.add_argument("--dT", type=float, default=40.0, help="允许温升 (K)")
    a = p.parse_args()

    if any(v <= 0 for v in (a.Vin, a.Vout, a.Pout, a.f, a.Ae, a.Aw, a.Bmax, a.J)):
        print("错误：主要输入必须为正")
        return 2
    if not (0 < a.duty <= 0.5):
        print("错误：duty 应在 (0, 0.5]，本脚本按单极性伏秒 Vin*duty/f 计算")
        return 2

    Ae_m2 = a.Ae * 1e-6
    T_hot = a.Tamb + a.dT
    Isec = a.Pout / a.Vout
    Ipri = a.Pout / (a.Vin * a.duty)  # 方波 buck-derived 近似

    # 原边最小匝数（由伏秒积），再枚举几个整数匝数组合挑最接近目标匝比者
    Np_min = a.Vin * a.duty / (Ae_m2 * a.Bmax * a.f)
    n_target = (a.Vin * a.duty) / a.Vout
    np_start = max(1, math.ceil(Np_min))
    candidates = []
    for np_try in range(np_start, np_start + 4):
        ns_try = max(1, round(np_try / n_target))
        dB_try = a.Vin * a.duty / (np_try * Ae_m2 * a.f)
        vout_try = a.Vin * a.duty * ns_try / np_try
        err = abs(vout_try / a.Vout - 1.0)
        ok_b = dB_try <= a.Bmax * 1.001
        candidates.append((np_try, ns_try, dB_try, vout_try, err, ok_b))
    valid = [c for c in candidates if c[5]]
    # 电压偏差最小者优先；偏差相同时选 dB 更大（匝数更少、磁芯利用率更高）者
    best = min(valid or candidates, key=lambda c: (c[4], -c[2]))
    Np, Ns = best[0], best[1]
    dB_actual, Vout_actual = best[2], best[3]
    n_actual = Np / Ns

    # 窗口核算（双绕组总铜面积 = 各绕组匝数 x 每匝铜截面积）
    A_cu_pri = Ipri / a.J  # 原边每匝铜截面积 mm2
    A_cu_sec = Isec / a.J  # 副边每匝铜截面积 mm2
    A_cu_total = Np * A_cu_pri + Ns * A_cu_sec
    A_win = a.Ku * a.Aw
    # AP[mm4] = 2 * Pout * 1e6 / (f * Ku * J[A/mm2] * dB)，方波双绕组
    AP_req_mm4 = 2.0 * a.Pout * 1e6 / (a.f * a.Ku * a.J * dB_actual)

    MLT = a.MLT if a.MLT > 0 else 4.5 * math.sqrt(a.Aw)
    mlt_note = "使用用户给定的 MLT" if a.MLT > 0 else "按 sqrt(Aw) 粗估 MLT，必须用实际磁芯/PCB 叠层重算"
    # 原边与副边电阻按各自铜截面积计算
    Rpri = RHO_CU_20 * (Np * MLT * 1e-3) / (A_cu_pri * 1e-6)
    Rsec = RHO_CU_20 * (Ns * MLT * 1e-3) / (A_cu_sec * 1e-6)
    factor = 1.0 + ALPHA_CU * (T_hot - 20.0)
    P_cu_dc = (Ipri * Ipri * Rpri + Isec * Isec * Rsec) * factor

    print("=" * 62)
    print("平面变压器初算结果 (仅计算，非实测)")
    print("=" * 62)
    print(f"输入: Vin={a.Vin} V, Vout={a.Vout} V, Pout={a.Pout} W, f={a.f:.6g} Hz, duty={a.duty}")
    print(f"      Ae={a.Ae} mm2, Aw={a.Aw} mm2, dBmax={a.Bmax} T, Ku={a.Ku}, J={a.J} A/mm2")
    print("-" * 62)
    print(f"原边电流(近似) Ipri : {Ipri:.2f} A")
    print(f"副边电流       Isec : {Isec:.2f} A")
    print(f"原边最小匝数   Np   : {Np_min:.2f} (伏秒积下限)")
    print("整数匝数组合候选     : Np/Ns | dB(T) | Vout(V) | 电压偏差 | 磁通合格")
    for c in candidates:
        mark = " <== 推荐" if (c[0], c[1]) == (Np, Ns) else ""
        print(f"                     {c[0]:2d}/{c[1]:2d} | {c[2]:.4f} | {c[3]:7.2f} | {c[4]*100:6.1f}% | {'是' if c[5] else '否'}{mark}")
    print(f"选定匝数 Np/Ns       : {Np}/{Ns}  (目标匝比 {n_target:.3f}, 实际 {n_actual:.3f})")
    print(f"对应输出电压(近似)   : {Vout_actual:.2f} V")
    print(f"实际磁通摆幅   dB   : {dB_actual:.4f} T  (目标 <= {a.Bmax:.4f} T)")
    print(f"窗口铜面积需求       : {A_cu_total:.2f} mm2  (可用 Ku*Aw = {A_win:.2f} mm2)"
          + ("  [窗口不足!]" if A_cu_total > A_win else "  [满足]"))
    print(f"AP 需求 / 实际 AP    : {AP_req_mm4:.0f} / {a.Ae * a.Aw:.0f} mm4")
    print(f"MLT                  : {MLT:.2f} mm  ({mlt_note})")
    print(f"直流铜损 @{T_hot:.0f}C     : {P_cu_dc:.2f} W  (未计高频 R_ac/Fr，实际会更高)")
    print(f"集肤深度 @f          : {skin_depth_mm(a.f):.4f} mm (铜 20C)")
    print("-" * 62)
    warnings = []
    if dB_actual > a.Bmax * 0.999:
        warnings.append("致命：dB 超上限，需增加 Np 或增大 Ae")
    if A_cu_total > A_win:
        warnings.append("致命：窗口不足，需增大 Aw、降低 J 或改磁芯/叠层")
    if abs(Vout_actual / a.Vout - 1.0) > 0.05:
        warnings.append("一般：匝数取整后输出电压偏差 >5%，需重算占空比或增减匝数")
    if a.f > 100000:
        warnings.append("一般：高频 PCB 绕组必须按 Dowell/场仿真核算交流电阻与邻近效应")
    warnings.append("必查：绝缘爬电/电气间隙/层间耐压/局放、漏感公差、磁芯损耗与温升")
    print("风险提示：" + "；".join(warnings))
    print("验证状态：仅计算 | 平面变压器需进一步做高频损耗、绝缘与热验证")
    print("=" * 62)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
