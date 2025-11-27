from modules.databases import Databases

def get_dam_limit(db_conn : Databases, idx_dam : int) : 
    # 댐 경계 수위 조회
    sql = f"""
        SELECT A.RESTRICT_WL , A.DESIGN_FL , A.CREST_ELV, A.MAX_DISCHARGE
        FROM TB_DAM_SPEC AS A
        LEFT JOIN TB_DAM_INFO AS B ON A.IDX_DAM_INFO = B.IDX_DAM_INFO
        WHERE B.IDX_AREA = {idx_dam};        
    """
    row = db_conn.execute(sql)[0]
    return {
        'restrict_wl' : float(row['restrict_wl']), # 홍수기제한수위
        'design_fl' : float(row['design_fl']), # 계획홍수위
        'crest_elv' : float(row['crest_elv']), # 정상표고
        'max_discharge' : float(row['max_discharge']), # 최대방류량
    }

def get_wl_limit(db_conn : Databases, idx_wl : int, max_discharge = None) : 
    # 하류 경계 수위 조회
    sql = f"""
        SELECT LEVEL_NORMAL, LEVEL_CAUTION, LEVEL_WARNING, LEVEL_DANGER 
        FROM TB_WL_LIMIT
        WHERE IDX_AREA = {idx_wl};        
    """
    row = db_conn.execute(sql)[0]
    return {
        'level_normal' : float(row['level_normal']), # 위험단계 [관심]
        'level_caution' : float(row['level_caution']), # 위험단계 [주의]
        'level_warning' : float(row['level_warning']), # 위험단계 [경계]
        'level_danger' : float(row['level_danger']), # 위험단계 [심각]
        'max_discharge': max_discharge ,
    }

def get_name_area (db_conn : Databases, idx_area : int) : 
    # 관측소 명칭 조회
    sql = f"""
        SELECT NAME_AREA FROM TB_AREA_AXIS WHERE IDX_AREA = {idx_area};        
    """
    row = db_conn.execute(sql)[0]
    return row['name_area']