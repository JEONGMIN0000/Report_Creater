# 1. import databases, graph_maker, query
from modules.databases import Databases 
import modules.graph_maker as graph_maker
import modules.query as query
import pandas as pd
import json

#docx
import os, glob
from docx import Document
from docx.shared import Cm


def report_maker(time, sim_start_time, idx_dam,  rf, inflow, rwl, wl, key_mapper, docx_dir):

    # 2. read data.json
    with open('./data.json','r') as f:
        data = json.load(f) # data.json 을 읽어서 python dict 로 저장

    time = data.get("time",[]) # list # 시뮬레이션 시간 (time step)
    rf = data.get("rf",[]) # list # 평균 강우량
    inflow = data.get("inflow",[]) # list # 댐 유입량
    discharge = data.get("discharge",{}) # dict # 댐 방류량 {auto, tech, rigid, airom}
    rwl = data.get("rwl",{}) # dict # 댐 수위 {auto, tech, rigid, airom}
    wl = data.get("wl",[]) # list[ [int, dict] ] # 하류 수위 #[ [하류 수위관측소 번호, {auto, tech, rigid, airom}] ] 
    key_mapper = {
        'auto' : "Auto ROM",
        'tech' : "Tech ROM",
        'rigid' : "Rigid ROM",
        'airom' : "AI ROM", 
        # 'pred' : "OBS", # 관측
    }

    idx_dam = 75 # 섬진강댐 번호
    sim_start_time = '2020-08-07 00:00' # 모의 기준시

    #-------------------------------------

    tmp = './tmp' # 이미지 임시 파일 저장 경로


    # 3. 차트 생성
    # (추가 개발 기능)
    # 차트 생성시에 각 수위 종류별 최대값에 마커를 찍어야함 (auto, tech, rigid, airom)
    # DB에서 댐, 하류별 수위 경계값을 조회해서 경계라인을 추가해야함.

    db_conn = Databases() # database 연결 객체
    dam_limit = query.get_dam_limit(db_conn, idx_dam) # 댐 수위 / 방류량 경계값 조회
    max_discharge= dam_limit['max_discharge'] # 댐 수위 / 방류량 경계값 조회 내부 max_discharge
    name_area_dam = query.get_name_area(db_conn, idx_dam) # 관측소명


    # 3-1. 시간을 datetime 형식의 Sequence 객체로 변환 (graph_maker.py / line 183 참고 )

    time_sequence = pd.date_range(time[0], periods=72, freq="H") # datetime 형식의 인덱스 생성 (20년 8월 7일 00시부터 72시간, 1시간 간격)
    dam_img_dir = f'{tmp}/dam_{name_area_dam}.png' # 댐 차트 이미지 저장 경로

    # 3-1. 댐 시뮬레이션 결과 차트 생성

    max_dwl_dict, max_doutflow_dict = graph_maker.plot_hydro_panels(
        rf, rwl, inflow, discharge, time_sequence,
        title=f"{sim_start_time} : {name_area_dam} 모의 결과", # 형식 :  "모의 기준시 : {관측소명} 모의 결과"
        save_path=dam_img_dir, 
        show=False,
        rain_ylim=(0, 50),     # 강우 0~50mm
        wl_ylim=(190,200),  # 수위
        flow_ylim=(0, 4000),     # 유량
        panel_ratio=(1, 2, 2),
        wl_limit_line=dam_limit,
        key_mapper = key_mapper,

        limit_lines = {
        "restrict_wl":("홍수기제한수위", "orange", "dotted"),
        "design_fl":("계획홍수위", "red", "dotted"),
        "crest_elv":("정상표고", "purple", "dotted")
        }
    )


    # 3-2. 하류 시뮬레이션 결과 차트 생성
    # 하류 시뮬레이션 결과에는 유입량은 배제하고 입력한다.

    river_img_dir_list = [] # 하류 이미지 파일 저장 경로 전체 (총 5개가 나와야함)
    max_wl_dicts = {} #수위 최대값들
    max_outflow_dicts= {} #방류량 최대값들
    for data in wl : 
        idx_wl = data[0] # 하류 수위관측소 번호
        data_wl = data[1]
        wl_limit = query.get_wl_limit(db_conn, idx_wl, max_discharge) # 하류 수위 경계값 조회
        name_area_wl = query.get_name_area(db_conn, idx_wl) # 관측소명

        river_img_dir = f'{tmp}/wl_{name_area_wl}.png' # 이미지 파일 저장 경로
        river_img_dir_list.append(river_img_dir) # 이미지 파일 경로를 배열로 저장
        
        max_wl_dict, max_outflow_dict = graph_maker.plot_hydro_panels(
            rf, data_wl, None, discharge, time_sequence,
            title=f"{sim_start_time} : {name_area_wl} 모의 결과", # 형식 :  "모의 기준시 : {관측소명} 모의 결과"
            save_path=river_img_dir, 
            show=False,
            rain_ylim=(0, 50),     # 강우 0~50mm
            wl_ylim=(2,8),  # 수위
            flow_ylim=(0,4000),     # 유량
            panel_ratio=(1, 2, 2),
            wl_unit="m",
            wl_limit_line=wl_limit,
            key_mapper = key_mapper,

            limit_lines = {
            "level_normal":("관심", "green", "dashed"),
            "level_caution":("주의", "yellow", "dotted"),
            "level_warning":("경계", "orange", "dashed"),
            "level_danger":("심각", "red", "dotted")
            }
        )

        max_wl_dicts[river_img_dir] = max_wl_dict #수위 최대값들
        max_outflow_dicts[river_img_dir] = max_outflow_dict #방류량 최대값들
        
        # 하류 관측소별로 그래프 이미지파일 생성(댐 시뮬레이션 결과 차트 참고)


    # 4. AI 예측 결과 분석
    # ※ data.json 으로부터 추출해야하는 보고서 주요 내용
    # - 전체 모의기간
    # - 모의 대상유역 : 일단스킵
    # - 총강우량 / 최대강우량
    # - 시나리오별 최대 수위
    # - 최대 유입량 / 방류량
    # - 댐 / 하류 수위 그래프 (위에서 저장한 파일 경로를 기반으로 )


    # 5. 보고서 문서 생성 및 저장
    # python-docx 라이브러리 활용
    # (참고자료) 보고서 생성결과 예시.docx 내용 참고해서 저장


    total_rf = sum(rf) #총 강우량
    max_rf = max(rf) #최대 강우량
    max_inflow = max(inflow) #최대 유입량
    inflow_max_index = inflow.index(max_inflow) #최대 유입량 index
    inflow_max_time = time[inflow_max_index] #최대 유입량 시간 (YYYY-mm-dd HH:MM)
    inflow_formatted_time = inflow_max_time[5:] #최대 유입량 시간에서 년도 삭제


    document = Document()
    document.add_heading(f'{name_area_dam} 홍수분석 모니터링 결과 리포트\n')

    p = document.add_paragraph(f'1. 모의기간 : {time[0]} - {time[-1]}')
    p = document.add_paragraph(f'2. 대상유역 : {name_area_dam}')
    p = document.add_paragraph(f'3. 총 강우량 : {total_rf:.3f} / 최대 강우량 : {max_rf:.3f}')
    p = document.add_paragraph('4. 시나리오 별 최대 수위 , 최대 유입/방류랑 :')
    p = document.add_paragraph(f'< {name_area_dam} > :')
    p = document.add_paragraph(f'- 최대 유입량 : {max_inflow:.3f} ({inflow_formatted_time})')

    #댐 수위, 유량
    for key in max_dwl_dict :
        max_dwl = max_dwl_dict.get(key)
        max_doutflow = max_doutflow_dict.get(key)
        p = document.add_paragraph(f'- {key_mapper.get(key)} : 최대 수위 {max_dwl[0]} ({max_dwl[1]}) / 최대 방류량 {max_doutflow[0]} ({max_doutflow[1]})')
    document.add_picture(f'{tmp}/dam_{name_area_dam}.png',width= Cm(16), height= Cm(14))

    #하류 수위, 유량
    for img_path in river_img_dir_list:
        p = document.add_paragraph(f"< {img_path.replace(f'{tmp}/wl_', '').replace('.png', '')} >")
        max_wl = max_wl_dicts.get(img_path)
        max_outflow = max_outflow_dicts.get(img_path)
        for key in max_wl:
            wl = max_wl[key]
            outflow = max_outflow[key]
            p = document.add_paragraph(f'- {key_mapper.get(key)} : 최대 수위 {wl[0]:.3f} ({wl[1]}) / 최대 방류량 {outflow[0]:.3f} ({outflow[1]})')
        document.add_picture(img_path, width=Cm(16), height=Cm(14))


    docx_dir = '결과보고서.docx' # 보고서 저장 경로
    document.save(docx_dir)
    print("보고서저장완료")


    # 6. 생성된 이미지 파일은 보고서 생성을 위해 만들어진 임시 파일이므로 가장 마지막에는 제거해야함.

    remove_files = glob.glob(f"{tmp}/*.png")
    for f in remove_files:
        os.remove(f)
        print(f"Deleted: {f}")

    #----------------------------------------
