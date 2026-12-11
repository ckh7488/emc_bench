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
      status: "재작업 중",
      modelKind: "kicad",
      note: "2차 검토 조건부 통과 — +선·−선 개별 선택 릴레이 및 16핀 제어 헤더 재작업 반영 중 (현재 표시는 2차 검토본 실물)"
    },
    "isn-t8": {
      status: "배치 완료",
      modelKind: "kicad",
      note: "4쌍·2쌍 통합 보드 KiCad 배치·검증 완료 (16핀 제어 헤더 정합 중)"
    },
    "bms-isn": {
      status: "배치 완료",
      modelKind: "kicad",
      note: "2선 통신선 측정기 KiCad 배치 및 RS-485 직류 부하 검증 완료"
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
      status: "설계 전",
      modelKind: "example",
      note: "공통 2층 USB 제어 보드(16핀 제어 헤더) 신규 설계 진행 중"
    },
    "probe-preamp": {
      status: "설계 전",
      modelKind: "example",
      note: "판넬 1(12월 말 발송) — 형태 예시 예정"
    },
    "comb": {
      status: "설계 전",
      modelKind: "example",
      note: "판넬 1(12월 말 발송) — 형태 예시 예정"
    }
  }
};
