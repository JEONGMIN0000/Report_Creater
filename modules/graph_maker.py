from typing import Sequence, Optional, Tuple
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

# 기본 한글 폰트(가능하면 적용), 마이너스 깨짐 방지
# plt.rcParams.setdefault("font.family", ["Malgun Gothic", "Apple SD Gothic Neo",
#                                         "NanumGothic", "DejaVu Sans"])
plt.rcParams['font.family'] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

def _to_datetime_index(t: Optional[Sequence], n: int) -> pd.DatetimeIndex:
    """
    t가 None이면 0..n-1 정수 인덱스를 시간축으로 사용(막대폭 자동 계산에 불리).
    권장: 실제 시간 전달.
    """
    if t is None:
        return pd.date_range("2000-01-01", periods=n, freq="T")  # 더미(1분 간격)
    # pandas 가 알아서 파싱 가능 (str, timestamp, datetime, int epoch 등)
    return pd.to_datetime(t)


def _as_1d(a: Sequence) -> np.ndarray:
    arr = np.asarray(a, dtype=float).ravel()
    return arr


def _infer_bar_width(times: pd.DatetimeIndex) -> float:
    """
    막대 너비를 Matplotlib date-number 단위로 추정.
    """
    if len(times) < 2:
        return 0.02  # 대충
    dn = mdates.date2num(times.to_pydatetime())
    deltas = np.diff(dn)
    if len(deltas) == 0:
        return 0.02
    w = np.median(deltas) * 0.9
    return float(w)


def plot_hydro_panels(
    rain_mm: Sequence, # 강우량
    wl_m: dict, # 수위
    inflow_cms: Sequence, # 유입량
    outflow_cms: Sequence, # 방류량
    t: Optional[Sequence] = None, # 시간축 (x축)
    title: Optional[str] = None, # 그래프 제목
    figsize: Tuple[float, float] = (12, 8), # 그래프 크기
    save_path: Optional[str] = None, # 그래프 이미지 저장 경로
    show: bool = True, # 그래프 팝업 표출 여부 
    rain_unit: str = "mm/h", # 강우량 단위
    wl_unit: str = "EL.m", # 수위 단위 (댐 : EL.m, 하류 : m)
    flow_unit: str = "m³/s", # 유입량 / 방류량 단위
    tight_layout: bool = True, # 그래프 레이아웃 여백 조정
    panel_ratio=(1, 1, 1),   #  (강우, 수위, 유량) 차트 높이 비율
    rain_ylim=None,   # 강우 그래프 y축 min/max 
    wl_ylim=None,     # 수위 그래프 y축 min/max 
    flow_ylim=None,   # 유량(유입량, 방류량) 그래프 y축 min/max
    wl_limit_line = None, # 수위 경계선
    limit_lines=None,
    key_mapper = None,
):
    """
    세로 3패널(강우/수위/유입·방류) 그래프를 생성.

    Parameters
    ----------
    rain_mm : Sequence[float]
        강우량(구간 누적 또는 강우강도). 양수 입력. 상단 패널에서 역축으로 표시.
    wl_m : Sequence[float]
        수위(m).
    inflow_cms : Sequence[float]
        유입량(m^3/s).
    outflow_cms : Sequence[float]
        방류량(m^3/s).
    t : Sequence[datetime-like or str], optional
        시간축. 길이는 위 4개와 동일 권장. None이면 더미 1분 간격으로 생성.
    title : str, optional
        전체 도표 제목.
    figsize : (w, h)
        그림 크기 인치.
    save_path : str, optional
        파일로 저장 경로. 확장자에 따라 포맷 결정(png, svg 등).
    show : bool
        plt.show() 실행 여부.
    rain_unit, wl_unit, flow_unit : str
        축 라벨 단위 표기.
    tight_layout : bool
        레이아웃 자동 여백 조정.

    Returns
    -------
    (fig, axes) : (matplotlib.figure.Figure, np.ndarray[Axes])
    """
    rain = _as_1d(rain_mm)
    # wl = _as_1d(wl_m)
    # inflow = _as_1d(inflow_cms)
    # outflow = _as_1d(outflow_cms)
    wl = wl_m
    inflow = inflow_cms
    outflow = outflow_cms
    
    #inflow nan 값 변환
    inflow_filter =  np.nan_to_num(inflow, nan=0)  

    if inflow_filter is not None :
        n = max(len(rain), len(wl), len(inflow), len(outflow))
    else :
        n = max(len(rain), len(wl), len(inflow) if inflow is not None else 0, len(outflow))
        

    

    # 길이 미스매치 시 뒤쪽을 NaN으로 패딩(시간을 기준으로 정렬된 동일 길이 시리즈 가정)
    def _pad(x):
        if len(x) == n:
            return x
        y = np.full(n, np.nan, dtype=float)
        y[: len(x)] = x
        return y

    # rain, wl, inflow, outflow = map(_pad, [rain, wl, inflow, outflow])

    times = _to_datetime_index(t, n)
    dn = mdates.date2num(times.to_pydatetime())
    bar_w = _infer_bar_width(times)

    fig, axes = plt.subplots(
        3, 1, figsize=figsize, sharex=True,
        gridspec_kw={"height_ratios": panel_ratio, "hspace": 0.06}
    )

    # 1) 강우(역축, 막대)
    ax_r = axes[0]
    ax_r.bar(dn, rain, width=bar_w, align="center", edgecolor="none")
    ax_r.set_ylabel(f"강우 ({rain_unit})")
    # 역축(위가 0, 아래로 증가)
    ax_r.invert_yaxis()
    if rain_ylim is not None:
        # 역축이라 (max, min) 순서로 전달
        y0, y1 = rain_ylim
        ax_r.set_ylim(y1, y0)
    ax_r.grid(True, axis="y", linestyle="--", alpha=0.4)

    # 2) 수위(선)
    ax_wl = axes[1]
    for key in key_mapper:
        wl_data = wl.get(key,[]) # 댐 수위
        ax_wl.plot(times, wl_data, linewidth=1.8 )
    ax_wl.set_ylabel(f"수위 ({wl_unit})")

    
    #최고 / 최저 수위
    wl_values = []
    for key in key_mapper:
        wl_values.extend(wl_data)
    
    min_wl = min(wl_values) if wl_values else 0 #수위 최소
    max_wl= max(wl_values) if wl_values else 0 #수위 최대
    dam_value = wl_limit_line.get("crest_elv") #댐 정상표고
    wl_value = wl_limit_line.get("level_danger") #하류 심각
    if dam_value:  # 댐
        min_wl_data = float(min_wl) -5
        max_wl_data = dam_value + 5
    elif wl_value:  # 하류
        min_wl_data = float(min_wl) * 0.7
        max_wl_data = (wl_value) * 1.1
    else: #정상표고, 심각 없을 때
        max_wl_data = max_wl  * 1.1 


    wl_ylim = (min_wl_data, max_wl_data)

    if wl_ylim is not None:
        ax_wl.set_ylim(wl_ylim)
    ax_wl.grid(True, linestyle="--", alpha=0.4)


    for key,(label, color, linestyle) in limit_lines.items():

        ax_wl.axhline(
                    y=wl_limit_line.get(key),
                    color=color,
                    linestyle=linestyle,
                    linewidth=1.5,
                )
        ax_wl.text(
                    x=t[10],
                    y=wl_limit_line.get(key),
                    s=f"{label} ({wl_limit_line.get(key)})",
                    color=color,
                    fontsize=10,
                    va='bottom',
                    ha='right'
                ) 
    
    #최고 수위 계산 및 표시
    max_dwl_dict = {} #최고수위 보고서용 
    max_wl_dict = {} #최고수위 보고서용 

    for key in key_mapper:
        wl_data = wl.get(key,[])
        max_wl = max(wl_data)
        max_index = wl_data.index(max_wl)
        max_time = times[max_index]
        formatted_time = max_time.strftime("%m-%d %H:%M")
    
        if inflow_filter is not None :
            max_dwl_dict[key] = (max_wl,formatted_time)  #최고수위 보고서용 
        else :
            max_wl_dict[key] = (max_wl,formatted_time) #최고수위 보고서용 
    
        #마커 (점) 
        ax_wl.plot(
            max_time,
            max_wl,
            marker='o',
            color='black',
            markersize=3
        )

        #텍스트
        ax_wl.text(
            x=max_time,
            y=max_wl + 0.15,
            s=f"Max. WL.: {max_wl:.2f} ({formatted_time})",
            color='black',
            fontsize=8,
            ha='left',
            va='bottom'
        )


    # 3) 유입/방류(선 2개)

    #최대 유량 (유입량 / 방류량)
    max_doutflow_dict = {} #최고방류량 보고서용
    max_outflow_dict = {} #최고방류량 보고서용
    if inflow_filter is not None:
        max_inflow = max(inflow_filter) #최대 유입량
    else:
        max_inflow = 0 

    for key in key_mapper:
        discharge_values = outflow.get(key,[]) # 댐 방류량
        max_outflow = max(discharge_values) #최대 방류량
        max_index = discharge_values.index(max_outflow)
        max_time = times[max_index]
        formatted_time = max_time.strftime("%m-%d %H:%M")  

        if inflow_filter is not None :
            max_doutflow_dict[key] = (max_outflow,formatted_time) #최고방류량 보고서용 
        else :
            max_outflow_dict[key] = (max_outflow,formatted_time) #최고방류량 보고서용

    max_discharge = wl_limit_line.get("max_discharge", 0) #계획 방류량 
    max_flow_data = max(max_inflow, max_outflow, max_discharge) * 1.1
    flow_ylim = (0, max_flow_data) 


    
    ax_q = axes[2]
    for key, value in key_mapper.items():
        discharge_data = outflow.get(key,[])
        l2, = ax_q.plot(times, discharge_data, linewidth=1.8, label=f"{value}")
    if inflow_filter is not None:
        l1, = ax_q.plot(times, inflow, linewidth=1.8, label=f"유입")    
    ax_q.set_ylabel(f"유량 ({flow_unit})")
    ax_q.grid(True, linestyle="--", alpha=0.4)
    if flow_ylim is not None:
        ax_q.set_ylim(flow_ylim)
        ax_q.legend(loc='upper center',bbox_to_anchor=(0.5, -0.2), ncols=5, frameon=False)

    ax_q.axhline(
                y=wl_limit_line.get("max_discharge"),
                color='red',
                linestyle="dashed",
                linewidth=1.5,
            )
    ax_q.text(
                x=t[10],
                y=wl_limit_line.get("max_discharge"),
                s=f"계획방류량 ({wl_limit_line.get('max_discharge')})",
                color='red',
                fontsize=10,
                va='bottom',
                ha='right'
            )

    # X축 포맷 (날짜 간결 표시)
    locator = mdates.AutoDateLocator()
    formatter = mdates.ConciseDateFormatter(locator)
    axes[-1].xaxis.set_major_locator(locator)
    axes[-1].xaxis.set_major_formatter(formatter)

    if title:
        fig.suptitle(title, y=0.98, fontsize=13, fontweight="bold")

    if tight_layout:
        fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")

    if show:
        plt.show()

    if inflow_filter is not None:
        return max_dwl_dict,max_doutflow_dict
    else :
        return max_wl_dict,max_outflow_dict


if __name__ == "__main__":
    # 그래프 저장 함수 사용 예시

    idx = pd.date_range("2020-08-07 00:00", periods=72, freq="H") # datetime 형식의 인덱스 생성 (20년 8월 7일 00시부터 72시간, 1시간 간격)
    
    # 강우, 댐 수위, 유입량, 방류량 샘플 데이터
    demo_rain = [0.021739130434782608, 0.004347826086956522, 0.4956521739130435, 0.8043478260869565, 2.782608695652174, 4.773913043478261, 2.8739130434782605, 0.8304347826086957, 0.7999999999999999, 3.243478260869565, 4.482608695652174, 3.3652173913043475, 18.33913043478261, 20.843478260869563, 13.530434782608696, 5.260869565217392, 6.004347826086957, 13.995652173913046, 9.665217391304347, 2.904347826086957, 1.7347826086956522, 6.378260869565217, 2.0652173913043477, 14.169565217391304, 4.639130434782608, 4.61304347826087, 25.721739130434784, 34.52608695652174, 21.656521739130437, 22.604347826086954, 14.830434782608696, 15.743478260869564, 7.378260869565218, 11.717391304347826, 12.069565217391302, 22.09130434782609, 24.39565217391304, 7.71304347826087, 1.6478260869565218, 5.8695652173913055, 0.8173913043478261, 0.043478260869565216, 0.0, 0.0, 0.0, 0.0, 0.2608695652173913, 2.973913043478261, 8.57391304347826, 3.92608695652174, 2.617391304347826, 0.1782608695652174, 0.021739130434782608, 0.06521739130434782, 0.10869565217391304, 0.2608695652173913, 0.1565217391304348, 0.0, 0.0, 0.0, 0.0, 0.0, 0.021739130434782608, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    demo_wl = [193.1, 192.8, 192.6, 192.5, 192.5, 192.5, 192.5, 192.4, 192.4, 192.4, 192.4, 192.3, 192.2, 192.0, 192.0, 192.3, 192.6, 193.0, 193.1, 193.1, 193.0, 192.9, 192.8, 192.7, 192.6, 192.6, 192.6, 192.6, 192.6, 192.8, 193.0, 193.2, 193.5, 194.0, 194.6, 195.0, 195.3, 195.6, 195.8, 196.0, 196.3, 196.5, 196.6, 196.7, 196.8, 196.8, 196.8, 196.7, 196.6, 196.5, 196.3, 196.3, 196.3, 196.2, 196.1, 196.0, 195.9, 195.8, 195.6, 195.4, 195.2, 195.1, 194.9, 194.7, 194.5, 194.3, 194.3, 194.2, 194.2, 194.3, 194.3, 194.3]
    demo_in = [240.5241241455078, 230.09567260742188, 220.7631072998047, 212.2796173095703, 204.6192626953125, 197.79832458496094, 192.5660858154297, 186.6793212890625, 189.86453247070312, 205.38584899902344, 229.62646484375, 231.47967529296875, 373.90350341796875, 663.8577880859375, 1192.2210693359375, 1826.1170654296875, 2154.778076171875, 2187.35595703125, 2399.416015625, 1756.6309814453125, 1499.2886962890625, 1141.39453125, 889.176025390625, 807.9515380859375, 747.595458984375, 672.8301391601562, 856.4440307617188, 1021.6763305664062, 1456.364990234375, 2206.739501953125, 2677.4140625, 2795.578125, 2802.573486328125, 3023.5869140625, 3083.951416015625, 3100.16650390625, 3198.785888671875, 3165.05419921875, 2668.990234375, 2322.875244140625, 2117.86083984375, 1912.737060546875, 1741.593994140625, 1630.95849609375, 1370.23291015625, 1128.2716064453125, 928.147705078125, 814.236328125, 748.4664916992188, 704.7625732421875, 685.3067626953125, 684.4022216796875, 631.4282836914062, 590.7233276367188, 532.2774047851562, 465.6265869140625, 402.3983459472656, 352.7489318847656, 312.76763916015625, 280.9811706542969, 256.55157470703125, 237.71009826660156, 223.11700439453125, 211.64588928222656, 202.46824645996094, 195.0615234375, 189.04443359375, 184.22491455078125, 180.40992736816406, 177.5255126953125, 175.50494384765625, 174.16441345214844]
    demo_out = [198.6,198.6,198.7,198.8,198.8,198.8,198.8,198.8,198.6,198.6,198.6,199.5,336.2,395,398.2,404.9,409.9,392.3,401.2,409.6,576.6,584.9,587.4,588.8,589.9,590.3,591.3,593.3,596.8,590,670.2,983.9,1405.2,1565.4,1573.5,1751.1,1851.8,1796.9,1851,1868.3,1852.6,1851.1,1850.5,1845.1,1838,1821.7,1800,1774.3,1836.5,1812.4,1782.4,1754.6,1839.5,1800.9,1759.1,1377.4,1184.6,1156.9,1124.5,1098.8,1071.6,1045.3,1017.7,987.6,957.8,910.9,875.3,847.9,818.6,789.7,761,733.4]

    # 샘플 데이터를 기반으로 그래프 생성
    # Save_path : 저장 경로
    plot_hydro_panels(
        demo_rain, demo_wl, demo_in, demo_out, idx,
        title="2020-08-07 00시 모의 결과 (섬진강댐)", save_path=None, show=True,
        rain_ylim=(0, 50),     # 강우 0~50mm
        wl_ylim=(190, 200),  # 수위 190, 200 EL.m
        flow_ylim=(0, 4500),     # 유량 0~600 m³/s
        panel_ratio=(1, 2, 2)
    )
