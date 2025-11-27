import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.dates import DateFormatter

# PyInstaller 실행 위치 기준
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))
    
csv_file = os.path.join(base_path, "result_SJ_WL.csv")

# CSV 읽기
df = pd.read_csv(csv_file)

# 첫 번째 컬럼(DateTime)을 datetime 형식으로 변환
time_col = df.columns[0]
df[time_col] = pd.to_datetime(df[time_col])

# ✅ 지점명 매핑
target_columns = {
    "SJ-main-79.6000": "GeumGok_Br.",
    "SJ-main-75.7530": "GoDal_Br.",
    "SJ-main-62.0000": "YeSeong_Br.",
    "SJ-main_down-32.0000": "NamDo_Br."
}

# ✅ 지점별 기준 수위
alert_levels = {
    "GeumGok_Br.": {"Attention": 50.19, "Watch": 53.19, "Warning": 54.09, "Emergency": 55.69},
    "GoDal_Br.": {"Watch": 49.78, "Warning": 51.48, "Emergency": 53.08},
    "YeSeong_Br.": {"Attention": 31.18, "Watch": 36.98, "Warning": 39.78, "Emergency": 42.68},
    "NamDo_Br.": {"Attention": 11.37, "Watch": 13.07, "Warning": 15.67, "Emergency": 18.17}
}

# ✅ 글꼴 및 스타일 설정
plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 24
plt.rcParams["axes.titlesize"] = 28
plt.rcParams["axes.labelsize"] = 24
plt.rcParams["xtick.labelsize"] = 22
plt.rcParams["ytick.labelsize"] = 22

# ✅ 기준선 색상
level_colors = {
     "Attention": "green",
     "Watch": "orange",
     "Warning": "red",
     "Emergency": "purple"
}

# ✅ 그래프 생성 및 저장
for col, station_name in target_columns.items():
    if col not in df.columns:
        print(f"컬럼 '{col}' 이(가) CSV에 없습니다! 건너뜀.")
        continue

    # ✅ 여백 자동 조정 + 추가 여유
    fig, ax = plt.subplots(figsize=(16, 9), constrained_layout=True)
#    fig.subplots_adjust(top=0.88, bottom=0.15)  # 타이틀 위 / X축 아래 여백 확보

    ax.plot(df[time_col], df[col], linestyle='-', linewidth=2.5, color='blue')

    ax.set_ylabel("Water level (EL.m)")
    ax.set_title(f"{station_name} Time-series Predicted WL.", pad=20)

    ax.yaxis.set_major_locator(ticker.MaxNLocator(5))
    ax.xaxis.set_major_locator(ticker.MaxNLocator(10))
    ax.xaxis.set_major_formatter(DateFormatter("%Y-%m-%d %H:%M"))
    plt.xticks(rotation=90)

    # ✅ 기준선 및 수치 텍스트 표시
    if station_name in alert_levels:
        for level_name, level_value in alert_levels[station_name].items():
            ax.axhline(
                y=level_value,
                color=level_colors[level_name],
                linestyle="--",
                linewidth=2,
            )
            ax.text(
                x=df[time_col].iloc[-1],
                y=level_value + 0.1,
                s=f"{level_name}: {level_value:.2f}",
                color=level_colors[level_name],
                fontsize=20,
                va='bottom',
                ha='right'
            )

    # ✅ 최고 수위 계산 및 표시
    max_value = df[col].max()
    max_index = df[col].idxmax()
    max_time = df[time_col].iloc[max_index]
    formatted_time = max_time.strftime("%m-%d %H:%M")

    # 마커 (파란 점)
    ax.plot(
        max_time,
        max_value,
        marker='o',
        color='blue',
        markersize=10
    )

    # 텍스트
    ax.text(
        x=max_time,
        y=max_value + 0.15,
        s=f"Max. WL.: {max_value:.2f} ({formatted_time})",
        color='blue',
        fontsize=20,
        ha='center',
        va='bottom'
    )

    # ✅ 그리드
    ax.grid(True, linestyle="--", alpha=0.7)

    # ✅ 저장
    png_filename = os.path.join(base_path, f"{station_name}_WL.png")
    plt.savefig(png_filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"{png_filename} 저장 완료!")

print("선택한 컬럼 그래프 저장 완료!")