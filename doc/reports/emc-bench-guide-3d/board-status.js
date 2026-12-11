// 오케스트레이터 전용 보드 상태 파일: ai/TASKS.md 기준 보드 진행 단계와 3D 실물/예시 구분을 관리합니다.
// 지원 상태: "설계 전" | "회로도" | "배치 완료" | "재작업 중" | "Claude 검토 통과"
// 지원 모델: "kicad" ("KiCad 실물") | "example" ("형태 예시")
window.GUIDE3D_BOARD_STATUS = {
  updatedAt: "2026-12-11",
  modelLabels: {
    kicad: "KiCad 실물",
    example: "형태 예시"
  },
  statusOrder: ["설계 전", "회로도", "배치 완료", "재작업 중", "Claude 검토 통과"],
  boards: {
    "lisn": {
      status: "배치 완료",
      modelKind: "kicad",
      note: "R2 EUT 탭·RF 대칭 + Claude DFM(+5V_VBUS C12/C13·J5 외곽 0.25 mm·ERC/DRC 0건) 반영 KiCad 실물 완료"
    },
    "isn-t8": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "4쌍·2쌍 통합 보드(16핀 헤더 + Claude DFM C9 +5V_VBUS·J10 0.25 mm·ERC/DRC 0건) KiCad 실물 완료"
    },
    "bms-isn": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "2선 통신선 측정기 KiCad 배치·RS-485 직류 부하 검증 및 Claude EMC 검토 통과"
    },
    "limiter": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "외장 리미터 KiCad 배치 및 Claude 독립 검토 통과 (판넬 2 직접 납땜)"
    },
    "iec100": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "IEC 100 Ω 및 20 dB 감쇠기 2구간 KiCad 배치·2 W 발열 검증 및 Claude 독립 검토 통과"
    },
    "coil-jig": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "코일 측정 지그 KiCad 배치 및 Claude 독립 검토 통과 (판넬 2 직접 납땜)"
    },
    "balun-cal": {
      status: "Claude 검토 통과",
      modelKind: "kicad",
      note: "판넬 2 교정 지그 2종(L-패드·OSL) Claude 검토 통과 · 판넬 1 발룬/SOLT는 설계 전(형태 예시)"
    },
    "ctrl": {
      status: "배치 완료",
      modelKind: "kicad",
      note: "공통 2층 USB 제어 보드(60×45 mm, 16핀 제어 헤더·TBD62003 7채널) KiCad 실물 배치·ERC/DRC 0건 완료"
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
