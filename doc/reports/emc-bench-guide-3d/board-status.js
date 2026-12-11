// 개별 보드 R3 및 12월 12일 판넬 2 최종 검토 기준입니다.
window.GUIDE3D_BOARD_STATUS = {
  updatedAt: "2026-12-12",
  panel2: {
    status: "판넬 2 최종 확정(Claude 판넬 검토 통과)",
    items: "12/17 시제품 제작용. 실장 좌표 262자리 일치, 우측 6보드 스텐실 개구 0개."
  },
  modelLabels: {
    kicad: "KiCad 실물",
    example: "형태 예시"
  },
  statusOrder: ["설계 전", "회로도", "배치 완료", "재작업 중", "Claude 검토 통과"],
  boards: {
    "lisn": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (C14 6.8 pF 5 µH 8코너 통과·대기 모드 60 V 과도 안전·키 달린 16핀 박스 헤더·ERC/DRC 0건)"
    },
    "isn-t8": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "145×111 mm 제작판. 초크 8개, L5 120 nH, L6 100 nH. 100 Mbit/s·1 Gbit/s의 오류 수는 1월에 실측합니다."
    },
    "bms-isn": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (L2 744272222 1-2/4-3 수정·차동 0.000 mm·RS-485 60 Ω·ERC/DRC 0건)"
    },
    "limiter": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (실크 겹침 0건·NUP2114 기호 교정·C6 통째 접지 유지·판넬 2 직접 납땜)"
    },
    "iec100": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (R3/R8 274 Ω 500 MHz ≥40.1 dB·실크 겹침 0건·판넬 2 직접 납땜)"
    },
    "coil-jig": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (J3 크래들 양면 GND 컷아웃 S2 통과·실크 겹침 0건·판넬 2 직접 납땜)"
    },
    "balun-cal": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "판넬 2 교정 지그 2종(L-패드·OSL) 보드 R3 통과·실크 0건. 판넬 1 발룬/SOLT는 설계 전(형태 예시)."
    },
    "ctrl": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "보드 R3 통과 (60×45 mm 공통 USB 제어 보드·U3.5 C16 100 nF 추가·16핀 키 달린 박스 헤더·ERC/DRC 0건)"
    },
    "probe-preamp": {
      status: "설계 전",
      modelKind: "example",
      note: "판넬 1(12월 말 발송) — 근접장 프로브 4종·프리앰프·교정 선로·L자 좌표 자 형태 예시 표시 중"
    },
    "comb": {
      status: "설계 전",
      modelKind: "example",
      note: "판넬 1(12월 말 발송) — USB-C·버튼·차폐 캔 콤 제너레이터 형태 예시 표시 중"
    }
  }
};
