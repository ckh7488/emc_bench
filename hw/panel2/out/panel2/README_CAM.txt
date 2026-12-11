================================================================================
EMC_BENCH PANEL 2 Rev1 — PCB 제작 / 부분 SMT+THT 실장 CAM 안내서
(대상 업체: KMT / 디바이스마트 / 아이씨뱅큐)
================================================================================

1. 판넬 기본 사양
   - 판넬 외곽 치수 : 304.00 × 295.00 mm (2L 양면, 11개 유닛 / 9종 모델)
   - 원판 / 동박    : FR-4 1.6 mm, 1 oz (35 µm) 확정 (2 oz 아님)
   - 표면처리/색상  : HASL (무연) 또는 ENIG, 녹색 솔더마스크, 백색 실크스크린
   - 이송 레일      : 좌우 8.0 mm (x=0–8, 296–304 mm), 상하 5.0 mm (y=0–5, 290–295 mm)
   - 툴링홀 (NPTH)  : Ø3.2 mm × 4개 — (4, 12), (4, 283), (300, 12), (300, 283) mm
   - 글로벌 피듀셜  : Ø1.0 mm 동박 / Ø2.0 mm 마스크 개구 × 3개 (비대칭 L형)
                      (4, 28), (4, 267), (300, 38) mm

2. ★ 중요 ★ 분리 가공 규칙 (V-CUT 절대 금지)
   - 전 구간 V-CUT 금지! Ø2.0 mm 라우터 밀링 + 마우스바이트 탭(43개) 분리.
   - 마우스바이트 홀: NPTH Ø0.5 mm, 0.8 mm 피치, 총 296홀 (NPTH.drl 포함).
   - 엣지 마운트 SMA(142-0701-851) 커넥터 변에는 탭이 전혀 없도록 설계됨.
   - 전 마우스바이트 홀/탭 ↔ 엣지 SMA 패드 최소 이격 ≥ 7.15 mm 검증 완료.
   - OSL_StarJig (x=197–287, y=232–287 mm) 탭 허용 구간:
     * 상변(y=232): x=207–237 mm 내 탭 2개 (x=214, 228 mm) — IEC100_Term 하변 직결
     * 하변(y=287): x=232–258 mm 내 탭 2개 (x=236, 250 mm) — 하단 레일 직결
     * 좌변/우변 및 상·하변 우측 SMA(J7, J12, J13) ±5 mm 구간 탭 절대 금지.

3. ★ 중요 ★ 부분 실장 & 스텐실 규칙 (좌/우 직선 분리: x = 194–197 mm)
   - 총 제작 수량   : 베어 판넬 4매 제작
     * 1매          : 좌측 구역(x < 194 mm) 5보드만 SMT+THT 실장, 우측 6보드는 베어 유지
     * 나머지 3매   : 전체 11보드 베어 PCB 납품
   - 스텐실(F_Paste.gtp):
     * 좌측 5보드(LISN_MAIN, ISN_T8, BMS_ISN, CTRL_1, CTRL_2)만 페이스트 개구 존재.
     * 우측 6보드(x ≥ 197 mm: Limiter2×2, 150_50_LPad_x2, IEC100_Term, OSL_StarJig, CoilJig)는
       F_Paste.gtp 내 페이스트 개구 0건 (스텐실 완전 차폐).
   - 좌측 실장 부품 수량 (panel2_cpl_vendor_left_only.csv / panel2_bom_vendor_left_only.csv):
     * 실장 좌표(CPL) : 260개 자리 (5개 보드 합계: LISN_MAIN 90 + ISN_T8 66 + BMS_ISN 12 + CTRL_1 46 + CTRL_2 46)
     * 실장 부품(BOM) : 261개 부품 (LISN_MAIN F1은 01110501Z 퓨즈클립 2개 1조 실장; 0215005.MXP 퓨즈 본체는 별도 동봉)
     * ISN_T8 L5      : BOM-97 AISC-1206-R12J-T (120 nH 1206 인덕터) 실장
     * 제외 항목(미실장): LISN_MAIN L7~L10 공심코일(DNP), ISN_T8 R25~R32/R41~R56(DNP),
       BMS_ISN R5~R8(DNP), 전 보드 M3 기구홀(H1~H4), TP1~TP2, NT1, 우측 6개 베어 보드 전체.
   - 주의 사항:
     * LISN_MAIN D3 : 현행 생산품 BZG03C75-M3_A-08 (Vishay 75 V Zener) 실장.
     * CTRL_1/2 C1/C4 : 1206 패드에 10 uF 50 V X7R (CL31B106KBHNNNE) 실장.
     * J_CTRL 2x8 박스헤더(61201621621): 실크 노치(키) 방향 확인 필수.

4. 동봉 파일 구성
   - gerbers/                         : 판넬 2 통합 Gerber (Protel 확장자) + Excellon PTH/NPTH 드릴 + 드릴맵
     * F_Cu.gtl, B_Cu.gbl             : 상/하면 동박
     * F_Mask.gts, B_Mask.gbs         : 상/하면 솔더마스크
     * F_Silkscreen.gto, B_Silkscreen.gbo : 상/하면 실크스크린
     * F_Paste.gtp                    : 상면 메탈마스크(좌측 5보드 전용, 우측 0개구)
     * Edge_Cuts.gm1                  : 외곽 및 밀링 라우팅 경로 (304 × 295 mm)
     * User_Drawings.gbr              : CAM 가공 주기 및 실장 분리선
     * PTH.drl, NPTH.drl              : 도금/비도금 드릴 (툴링홀+마우스바이트 포함)
   - panel2_cpl_vendor_left_only.csv  : 좌측 5보드 전용 판넬 전역 Pick-and-Place 좌표
   - panel2_bom_vendor_left_only.csv  : 좌측 5보드 전용 실장 BOM (CPL 1:1 일치)
   - panel2_fab_drawing.svg           : CAM 가공 도면 (치수/탭/SMA/분리선 시각화)
   - boards/<model>/                  : 9종 개별 모델별 단독 Gerber + Drill + CPL (업체 검토/참고용)
================================================================================
