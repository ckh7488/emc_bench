/*
 * products-panel2.js — 판넬 2 실물 보드 5종 등록 + LISN/ISN_T8 KiCad GLB 히트존 설정 (D4-Stage1)
 * 고전 <script> IIFE. fetch / ES 모듈 / CDN 없음. file:// 더블클릭에서 동작합니다.
 *
 * 등록 제품:
 *   1) bms-isn   : 2선 통신선 측정기 (BMS_ISN, 80 × 55 mm)
 *   2) limiter   : 외장 리미터 (Limiter2, 38 × 55 mm × 2장)
 *   3) iec100    : 감쇠기 포함 IEC100 보드 (IEC100_Term, 65 × 100 mm)
 *   4) coil-jig  : 코일 측정 지그 (CoilJig, 75 × 40 mm)
 *   5) balun-cal : 발룬·교정 보드 (판넬 2 실물 L-패드 45×60 + OSL 90×55, 판넬 1 발룬/SOLT 예정)
 */
(function () {
  'use strict';

  window.GUIDE3D_PRODUCTS = window.GUIDE3D_PRODUCTS || [];
  window.GUIDE3D_SCHEMATICS = window.GUIDE3D_SCHEMATICS || {};
  window.GUIDE3D_KICAD_CONFIGS = window.GUIDE3D_KICAD_CONFIGS || {};

  var SCHEM = window.GUIDE3D_SCHEMATICS;

  /* --------------------------------------------------------------------------
   * SVG 회로도 생성 도우미 (ATLAS 팔레트, 440 × 210)
   * -------------------------------------------------------------------------- */
  function svgWrap(id, title, subtitle, desc, body) {
    return [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" role="img" aria-label="' + title + '. ' + desc + '">',
      '  <title>' + title + '</title>',
      '  <desc>' + desc + '</desc>',
      '  <defs>',
      '    <marker id="' + id + '-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">',
      '      <path d="M0 0l8 4-8 4z" fill="#197d71"/>',
      '    </marker>',
      '  </defs>',
      '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
      '  <g font-family="system-ui, \'Malgun Gothic\', sans-serif" fill="#172e33">',
      '    <text x="14" y="21" font-size="11.5" font-weight="700">' + title + '</text>',
      '    <text x="426" y="21" text-anchor="end" font-size="8.8" fill="#5f737b">' + subtitle + '</text>',
      '    <line x1="14" y1="29" x2="426" y2="29" stroke="#d9e1e4" stroke-width="1"/>',
      body,
      '  </g>',
      '</svg>'
    ].join('\n');
  }

  function svgBox(x, y, w, h, lines, opt) {
    opt = opt || {};
    var fill = opt.fill || (opt.accent ? '#eaf4f1' : (opt.warn ? '#fdf4ec' : (opt.dark ? '#172e33' : '#ffffff')));
    var stroke = opt.stroke || (opt.warn ? '#cf752d' : (opt.dark ? '#172e33' : '#197d71'));
    var textCol = opt.dark ? '#ffffff' : '#172e33';
    var subCol = opt.dark ? '#eaf4f1' : (opt.warn ? '#cf752d' : '#5f737b');
    var dash = opt.dashed ? ' stroke-dasharray="4 2"' : '';
    var y0 = y + h / 2 - (lines.length - 1) * 6.5 + 3.5;
    var tspans = lines.map(function (ln, idx) {
      var col = idx === 0 ? textCol : subCol;
      var fw = idx === 0 ? '700' : '500';
      var fs = idx === 0 ? '9.4' : '8.2';
      return '<tspan x="' + (x + w / 2) + '" dy="' + (idx ? 13 : 0) + '" fill="' + col + '" font-weight="' + fw + '" font-size="' + fs + '">' + ln + '</tspan>';
    }).join('');
    return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="5" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1.3"' + dash + '/>' +
           '<text x="' + (x + w / 2) + '" y="' + y0 + '" text-anchor="middle">' + tspans + '</text>';
  }

  function svgArrow(id, d, dashed) {
    return '<path d="' + d + '" fill="none" stroke="#197d71" stroke-width="1.7"' + (dashed ? ' stroke-dasharray="4 3"' : '') + ' marker-end="url(#' + id + '-arr)"/>';
  }

  function svgBanner(y, text, isWarn) {
    var fill = isWarn ? '#fdf4ec' : '#172e33';
    var stroke = isWarn ? '#cf752d' : '#172e33';
    var col = isWarn ? '#cf752d' : '#ffffff';
    return '<rect x="14" y="' + y + '" width="412" height="24" rx="4" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1.2"/>' +
           '<text x="220" y="' + (y + 15.5) + '" text-anchor="middle" font-size="8.8" font-weight="700" fill="' + col + '">' + text + '</text>';
  }

  /* ==========================================================================
   * 1. 2선 통신선 측정기 (BMS_ISN · 80 × 55 mm)
   * ========================================================================== */
  SCHEM['bms-ports'] = svgWrap('bms-ports', '양단 2선 통신 나사 단자대 (시험 대상 ↔ 보조 장비)', '5.08 mm 2핀 ×2',
    '시험 대상 측(J1)과 보조 장비 측(J2)의 2선 차동 통신선(CAN H/L 또는 RS-485 A/B)을 대칭 배선으로 연결합니다.',
    svgBox(14, 42, 118, 96, ['시험 대상 측 (J1)', 'CAN_H / RS-485 A', 'CAN_L / RS-485 B', '왼쪽 보드 끝'], { accent: true }) +
    svgBox(158, 42, 124, 96, ['대칭 차동 배선', '길이 오차 0.000 mm', '직렬 초크 2단 경유', '150 Ω 분배망 분기']) +
    svgBox(308, 42, 118, 96, ['보조 장비 측 (J2)', 'CAN_H / RS-485 A', 'CAN_L / RS-485 B', '오른쪽 보드 끝'], { accent: true }) +
    svgArrow('bms-ports', 'M132 74H156') +
    svgArrow('bms-ports', 'M132 106H156') +
    svgArrow('bms-ports', 'M282 74H306') +
    svgArrow('bms-ports', 'M282 106H306') +
    svgBanner(154, '2선 직렬 통신(CAN 500 kbps · RS-485) 전용 — 직류 전원 중첩 금지 (초크 정격 150 mA)', true)
  );

  SCHEM['bms-chokes'] = svgWrap('bms-chokes', '직렬 2단 공통모드 초크 (외부 노이즈 차단)', '100 µH + 2.2 mH + 0 Ω 우회',
    '고주파용 100 µH 초크(L1)와 저주파용 2.2 mH 초크(L2)를 직렬로 두어 150 kHz~30 MHz 전 구간에서 외부 공통모드 노이즈를 막습니다.',
    svgBox(14, 46, 80, 74, ['시험 대상', '및 분배망', '분기점'], { accent: true }) +
    svgBox(112, 46, 98, 74, ['고주파 초크 L1', '100 µH (TDK)', '기생용량 차폐', '150 mA 정격']) +
    svgBox(228, 46, 98, 74, ['저주파 초크 L2', '2.2 mH (Würth)', '150 kHz > 2 kΩ', '830 mA 정격'], { accent: true }) +
    svgBox(344, 46, 82, 74, ['보조 장비', '외부 노이즈', '차단 출력'], { dark: true }) +
    svgArrow('bms-chokes', 'M94 72H110') + svgArrow('bms-chokes', 'M94 94H110') +
    svgArrow('bms-chokes', 'M210 72H226') + svgArrow('bms-chokes', 'M210 94H226') +
    svgArrow('bms-chokes', 'M326 72H342') + svgArrow('bms-chokes', 'M326 94H342') +
    svgBox(112, 132, 214, 34, ['비교 시험용 0 Ω 우회 패드 (R5–R8 · 미실장)', '초크 유무 비교 시에만 0 Ω 저항 장착'], { warn: true, dashed: true }) +
    svgBanner(174, '150 kHz–30 MHz 공통모드 임피던스 147.8–148.8 Ω (기준 150 ± 20 Ω 충족)', false)
  );

  SCHEM['bms-tap'] = svgWrap('bms-tap', '150 Ω 분배망 · 이중 직류 차단 출력 (50 Ω SMA)', 'RS-485 직류 부하 60 Ω 유지',
    '각 선에 100 nF 커패시터(C1/C2)를 먼저 두어 직류 부하를 60 Ω 그대로 지키고, 402 Ω ×2 병렬(201 Ω/선)과 1 µF 직류 차단(C3)을 거쳐 SMA로 출력합니다.',
    svgBox(14, 42, 74, 42, ['선 A (H)', '100 nF C1', '100 V C0G'], { accent: true }) +
    svgBox(14, 96, 74, 42, ['선 B (L)', '100 nF C2', '100 V C0G'], { accent: true }) +
    svgBox(104, 42, 88, 42, ['201 Ω', '402 Ω ×2 병렬', '0.1% 정밀']) +
    svgBox(104, 96, 88, 42, ['201 Ω', '402 Ω ×2 병렬', '0.1% 정밀']) +
    svgBox(212, 58, 102, 64, ['공통 노드 합산', '+ 1 µF 직류 차단', '(C3 · 100 V)', '하단 접지 킵아웃'], { warn: true }) +
    svgBox(332, 58, 94, 64, ['측정 포트 J3', '50 Ω 동축 SMA', '분배 9.57 dB', '직류 누설 0 V'], { dark: true }) +
    svgArrow('bms-tap', 'M88 63H102') + svgArrow('bms-tap', 'M88 117H102') +
    svgArrow('bms-tap', 'M192 63H202V82H210') + svgArrow('bms-tap', 'M192 117H202V98H210') +
    svgArrow('bms-tap', 'M314 90H330') +
    svgBanner(152, '이중 직류 차단: RS-485 최소 부하(≥ 54 Ω) 및 CAN(≥ 45 Ω) 기준 60.0 Ω 완벽 충족', false)
  );

  /* ==========================================================================
   * 2. 외장 리미터 (Limiter2 · 38 × 55 mm)
   * ========================================================================== */
  SCHEM['lim-gdt'] = svgWrap('lim-gdt', '1차 가스 방전관 · 입출력 250 V 직류 차단', 'GDT 90 V + 0.1 µF ×2',
    '큰 서지가 들어오면 1차 가스 방전관(GDT)이 방전해 에너지를 접지로 빼고, 250 V C0G 커패시터가 직류 성분을 차단합니다.',
    svgBox(14, 52, 88, 72, ['입력 단자 J1', '50 Ω SMA', '과도 신호 유입'], { accent: true }) +
    svgBox(122, 52, 96, 72, ['가스 방전관', '2053-09-SM', '1차 서지 방전', '접지 바이패스'], { warn: true }) +
    svgBox(238, 52, 86, 72, ['직류 차단', '0.1 µF 250 V', 'C0G 1812', '직류 완벽 차단']) +
    svgBox(344, 52, 82, 72, ['2단 9 dB', '전력 감쇠기로', '전달'], { dark: true }) +
    svgArrow('lim-gdt', 'M102 88H120') + svgArrow('lim-gdt', 'M218 88H236') + svgArrow('lim-gdt', 'M324 88H342') +
    svgBanner(150, '직류·저주파 과도 전류가 분석기 입력으로 직접 들어가는 것을 1차로 막습니다', false)
  );

  SCHEM['lim-pad'] = svgWrap('lim-pad', '2단 9 dB 2 W 전력 감쇠기 (6 dB + 3 dB)', '2512 2 W 저항 · RL 51 dB',
    '6 dB와 3 dB 파이(Π)형 감쇠기를 2단으로 이어 합계 8.98 dB를 줄이고, 큰 전력이 들어와도 2512 2 W 저항이 안전하게 열을 분산합니다.',
    svgBox(14, 52, 86, 72, ['1차 보호 후', '50 Ω 경로', '입력 정합'], { accent: true }) +
    svgBox(118, 52, 98, 72, ['1단 6.0 dB', '150 Ω / 68∥82 Ω', '2512 2 W 저항', 'RL 56.7 dB']) +
    svgBox(234, 52, 98, 72, ['2단 3.0 dB', '220+68 / 27∥47 Ω', '2512 2 W 저항', 'RL 45.7 dB']) +
    svgBox(350, 52, 76, 72, ['고속 클램프', '합계 8.98 dB', 'RL 51.2 dB'], { dark: true }) +
    svgArrow('lim-pad', 'M100 88H116') + svgArrow('lim-pad', 'M216 88H232') + svgArrow('lim-pad', 'M332 88H348') +
    svgBanner(150, '단독 9 dB만으로는 2 W 입력 시 +24 dBm → 처음 시험은 IEC100 보드의 40 dB 감쇠기 사용', true)
  );

  SCHEM['lim-clamp'] = svgWrap('lim-clamp', '고속 다단 다이오드 클램프 및 출력 단자', 'BAV99 + BAS70-04 + NUP2114',
    '고속 스위칭 다이오드(BAV99), 쇼트키 다이오드(BAS70-04), 저용량 정전기 보호 소자(NUP2114)가 3단으로 잔류 피크 전압을 잘라 줍니다.',
    svgBox(14, 50, 86, 72, ['BAV99', '1단 클램프', '±0.7 V 제한'], { accent: true }) +
    svgBox(116, 50, 92, 72, ['BAS70-04', '쇼트키 클램프', '±0.4 V 미세 제한']) +
    svgBox(224, 50, 96, 72, ['NUP2114', '초고속 정전기', '저용량 보호'], { warn: true }) +
    svgBox(336, 50, 90, 72, ['출력 단자 J2', '0.1 µF DC차단', '50 Ω SMA'], { dark: true }) +
    svgArrow('lim-clamp', 'M100 86H114') + svgArrow('lim-clamp', 'M208 86H222') + svgArrow('lim-clamp', 'M320 86H334') +
    svgBanner(148, '경고(기판 앞뒷면 인쇄): "증폭기 직결 금지" — 강한 송신 증폭기 출력을 바로 꽂지 마세요', true)
  );

  /* ==========================================================================
   * 3. 감쇠기 포함 IEC100 보드 (IEC100_Term · 65 × 100 mm)
   * ========================================================================== */
  SCHEM['iec-atten-a'] = svgWrap('iec-atten-a', '1구간 20 dB 2 W 감쇠기 (ATTEN-A)', '120 Ω ×2 ∥ + 249 Ω + 120 Ω ×2 ∥',
    '대칭 2 W 2512 파이(Π)형 감쇠기 첫 구간입니다. 2 W(+33 dBm) 연속 입력 시에도 소자 온도가 62 °C(2 oz) 이하로 안전합니다.',
    svgBox(14, 48, 76, 74, ['입력 J1', '50 Ω SMA', '최대 2 W'], { accent: true }) +
    svgBox(108, 48, 92, 74, ['입력 션트', '120 Ω ×2 병렬', '= 60 Ω (4 W)', '각 0.82 W 소비']) +
    svgBox(216, 48, 88, 74, ['직렬 저항', '249 Ω 2 W', '2512 정밀', '0.32 W 소비'], { accent: true }) +
    svgBox(320, 48, 106, 74, ['출력 션트 → J2', '120 Ω ×2 병렬', '감쇠 20.17 dB', 'RL 43.0 dB'], { dark: true }) +
    svgArrow('iec-atten-a', 'M90 85H106') + svgArrow('iec-atten-a', 'M200 85H214') + svgArrow('iec-atten-a', 'M304 85H318') +
    svgBanner(148, '이중 비아 실드 펜스로 하단 2구간과 차폐 — 앞뒤 대칭이라 어느 쪽에 꽂아도 동일', false)
  );

  SCHEM['iec-atten-b'] = svgWrap('iec-atten-b', '2구간 20 dB 2 W 감쇠기 · 직렬 40 dB 안전 확인', 'ATTEN-A + ATTEN-B = 40.35 dB',
    '1구간(ATTEN-A)과 2구간(ATTEN-B)을 동축 케이블로 직렬 연결하면 합계 40.35 dB가 되어 2 W 입력도 −7.34 dBm으로 분석기 한도(−5 dBm) 아래로 낮춥니다.',
    svgBox(14, 48, 92, 74, ['1구간 출력', 'J2 → J3 연결', '+12.8 dBm', '(2 W 입력 시)'], { accent: true }) +
    svgBox(124, 48, 114, 74, ['2구간 ATTEN-B', '동일 20.17 dB Π패드', '이중 비아 차폐벽', '40.35 dB 달성'], { accent: true }) +
    svgBox(256, 48, 80, 74, ['출력 J4', '50 Ω SMA', '−7.34 dBm'], { dark: true }) +
    svgBox(350, 48, 76, 74, ['LibreVNA', '한도 −5 dBm', '여유 2.34 dB'], { warn: true }) +
    svgArrow('iec-atten-b', 'M106 85H122') + svgArrow('iec-atten-b', 'M238 85H254') + svgArrow('iec-atten-b', 'M336 85H348') +
    svgBanner(148, '처음 전원선 측정기(LISN) 안전 확인 시 이 20 dB 2구간을 직렬(40 dB)로 사용합니다', false)
  );

  SCHEM['iec-term'] = svgWrap('iec-term', '50 Ω 4 W 시험용 부하 · IEC 100 Ω 종단 · 250 V 직류 차단', '보드 하단 보조 측정 3종',
    '초기 피크 확인용 50 Ω 4 W 더미 로드, 통신선 검증용 IEC 100 Ω 종단, 250 V 직류 차단기를 한 보드 하단에 모았습니다.',
    svgBox(14, 44, 128, 86, ['50 Ω 4 W 시험용 부하', '100 Ω 2 W ×2 병렬', 'J5 SMA 입력', '초기 과도 피크 확인용'], { warn: true }) +
    svgBox(156, 44, 128, 86, ['IEC 100 Ω 2 W 종단', 'J6 SMA + J9 2핀 헤더', '이더넷·통신선', '기준 부하 검증용'], { accent: true }) +
    svgBox(298, 44, 128, 86, ['250 V 직류 차단기', 'J7 → 0.1 µF C0G → J8', '1812 고내압 250 V', '계측기 직류 유입 방지'], { dark: true }) +
    svgBanner(152, '측정 장비(LibreVNA) 연결 전 50 Ω 4 W 더미 부하로 순간 피크 크기를 먼저 확인하세요', false)
  );

  /* ==========================================================================
   * 4. 코일 측정 지그 (CoilJig · 75 × 40 mm)
   * ========================================================================== */
  SCHEM['coil-cradle'] = svgWrap('coil-cradle', '48 × 26 mm 공심 코일 거치대 (2.5 µH 검증)', 'J1 ↔ DUT ↔ J2 (50 Ω)',
    '직경 20 mm 보빈에 직접 감은 2.5 µH 공심 코일을 42 mm 외측 구멍 또는 30 mm 내측 패드에 납땜해 유도 용량과 자기 공진 주파수를 잽니다.',
    svgBox(14, 48, 84, 76, ['포트 1 (J1)', '50 Ω SMA', '분석기 송신'], { accent: true }) +
    svgBox(118, 42, 204, 88, ['공심 코일 거치대 (48 × 26 mm)', '외측 Ø1.8 mm 구멍(42 mm) · 내측 탭(30 mm)', '목표: 2.5 µH ±10% (2.25–2.75 µH)', '자기 공진 주파수(SRF) ≥ 120 MHz'], { warn: true }) +
    svgBox(342, 48, 84, 76, ['포트 2 (J2)', '50 Ω SMA', '또는 1포트 접지'], { dark: true }) +
    svgArrow('coil-cradle', 'M98 86H116') + svgArrow('coil-cradle', 'M322 86H340') +
    svgBanner(152, '권선 간격(피치)을 조절해 2.5 µH로 맞춘 뒤 전원선 측정기(LISN)에 옮겨 납땜합니다', false)
  );

  SCHEM['coil-cal'] = svgWrap('coil-cal', '하단 기준면 OSL · Thru 교정 구역', 'Open · Short · 50 Ω · Thru',
    '코일을 재기 전에 보드 하단의 개방(Open)·단락(Short)·50 Ω 부하(100 Ω 0.1% ×2 병렬)·직결(Thru) 패드로 분석기 기준면을 맞춥니다.',
    svgBox(14, 48, 92, 76, ['개방 (Open)', '빈 기준 패드', '기생 용량 보정']) +
    svgBox(120, 48, 92, 76, ['단락 (Short)', '접지 직결 패드', '잔류 유도 보정']) +
    svgBox(226, 48, 96, 76, ['50.0 Ω 부하', '100 Ω 0.1% ×2', '병렬 정밀 종단'], { accent: true }) +
    svgBox(336, 48, 90, 76, ['직결 (Thru)', '50 Ω 기준선', '2포트 통과 보정'], { dark: true }) +
    svgBanner(152, '지그 자체의 기생 성분을 먼저 교정해야 120 MHz 이상 자기 공진 주파수를 정확히 잴 수 있습니다', false)
  );

  /* ==========================================================================
   * 5. 발룬·교정 보드 (판넬 2 실물 L-패드 + OSL / 판넬 1 발룬·SOLT 예정)
   * ========================================================================== */
  SCHEM['cal-lpad'] = svgWrap('cal-lpad', '150 ↔ 50 Ω 최소손실 L-패드 2채널 (KiCad 실물)', '45 × 60 mm · 2채널 대칭',
    '150 Ω 통신선 측정기와 50 Ω 분석기(LibreVNA) 사이 임피던스를 맞추는 최소손실 저항 회로입니다. 반사손실 57 dB 이상, 삽입손실 9.98 dB입니다.',
    svgBox(14, 48, 86, 74, ['150 Ω 측', 'J1 / J3 SMA', 'RL 57.7 dB'], { accent: true }) +
    svgBox(118, 48, 102, 74, ['직렬 122.9 Ω', '150 Ω ∥ 680 Ω', '이론치 122.5 Ω']) +
    svgBox(236, 48, 96, 74, ['병렬 61.1 Ω', '75 Ω ∥ 330 Ω', '접지 분기']) +
    svgBox(348, 48, 78, 74, ['50 Ω 측', 'J2 / J4 SMA', 'RL 63.1 dB'], { dark: true }) +
    svgArrow('cal-lpad', 'M100 85H116') + svgArrow('cal-lpad', 'M220 85H234') + svgArrow('cal-lpad', 'M332 85H346') +
    svgBanner(148, '전력 삽입손실 9.98 dB (150 ↔ 50 Ω 이론 최소치 9.96 dB) · 2채널 동일 구성 (Claude 검토 통과)', false)
  );

  SCHEM['cal-osl'] = svgWrap('cal-osl', 'OSL 기준면 · 50 Ω 3포트 스타 분배기 (KiCad 실물)', '90 × 55 mm · 17.4 Ω ×3',
    '왼쪽은 LISN 바나나 잭·이더넷 RJ45 8선 공통모드 교정단, 오른쪽은 중앙 차폐 펜스로 격리된 3포트 50 Ω 스타 분배기(−6.12 dB)입니다.',
    svgBox(14, 44, 126, 86, ['LISN · ISN 교정단', '바나나 O/S/50/150 Ω', 'RJ45 8선 공통 단락', '150 Ω 독립 SMA 부하'], { accent: true }) +
    svgBox(158, 44, 122, 86, ['중앙 실드 펜스', '이중 접지 비아 벽', '교정단 ↔ 분배기', '간섭 차단'], { warn: true }) +
    svgBox(298, 44, 128, 86, ['3포트 스타 분배기', '34.8 Ω ×2 ∥ = 17.4 Ω', '입력 51.1 Ω (RL 39 dB)', '포트 분배 −6.12 dB'], { dark: true }) +
    svgBanner(150, '바나나 잭 하단 너트 간섭 방지: 금속 기준판 M3 스페이서 반드시 15 mm 이상 사용', true)
  );

  SCHEM['cal-panel1'] = svgWrap('cal-panel1', '판넬 1 발룬(1:2) · 100 Ω 교정 보드 (설계 전 예정)', '80 × 55 mm ×2 · 4층 12월 말',
    '판넬 1(4층 기판, 12월 말 발송 예정)에 들어갈 1:2 차동 변환기(발룬)와 100 Ω 차동 교정(SOLT/2x-Thru) 보드입니다.',
    svgBox(14, 48, 192, 78, ['1:2 차동 변환 보드 (Balun2P)', '80 × 55 mm · 4층 1 oz', '50 Ω 불평형 ↔ 100 Ω 차동 변환', '현재: 설계 전 (형태 예시)'], { warn: true, dashed: true }) +
    svgBox(234, 48, 192, 78, ['100 Ω 차동 교정 보드 (SOLT_100R)', '80 × 55 mm · 4층 1 oz', 'Open / Short / Load / 2x-Thru', '현재: 설계 전 (형태 예시)'], { warn: true, dashed: true }) +
    svgBanner(150, '판넬 2 교정 지그 2종(L-패드·OSL)은 KiCad 실물 완료 · 판넬 1 2종은 12월 말 설계 예정', false)
  );

  /* ==========================================================================
   * 6. 판넬 2 제품 5종 등록 (window.GUIDE3D_PRODUCTS)
   * ========================================================================== */
  function registerGlbProduct(def) {
    window.GUIDE3D_PRODUCTS.push({
      id: def.id,
      name: def.name,
      shortName: def.shortName,
      status: 'ready',
      sizeMm: def.sizeMm,
      panelNote: def.panelNote,
      specIds: def.specIds,
      summary: def.summary,
      kicadModel: {
        source: 'kicad-gltf',
        glbId: def.glbId || def.id,
        glbPath: def.glbPath,
        note: def.kicadNote || 'KiCad 10.0 실물 3D 내보내기 (기준판 M3 스페이서 15 mm)'
      },
      defaultCamera: def.defaultCamera,
      blocks: def.blocks,
      build: function (THREE, PARTS) {
        if (def.multi && window.GUIDE3D_GLB) {
          return window.GUIDE3D_GLB.buildMultiBoard(THREE, PARTS, def.multi);
        }
        if (window.GUIDE3D_GLB && window.GUIDE3D_GLB.hasModel(def.glbId || def.id)) {
          return window.GUIDE3D_GLB.buildSingleBoard(THREE, PARTS, def.single);
        }
        // 폴백: GLB 스크립트가 빠졌을 때 빈 보드 크기로 안전 대체
        var g = new THREE.Group();
        var hm = {};
        var plate = PARTS.createReferencePlate(def.fallbackW + 80, def.fallbackD + 70);
        g.add(plate); hm['reference-plate'] = plate;
        var bd = PARTS.createBoard({ wMm: def.fallbackW, dMm: def.fallbackD, standoffHeightMm: 15, silkTitle: def.shortName });
        PARTS.tagPart(bd, { id: def.id + '-fallback', name: def.name, role: def.summary, caution: 'GLB 파일을 찾을 수 없어 크기 예시로 표시합니다.' });
        g.add(bd); hm[def.id + '-fallback'] = bd;
        return { group: g, highlightMap: hm, source: 'procedural' };
      }
    });
  }

  // 1) BMS_ISN (80 x 55 mm)
  registerGlbProduct({
    id: 'bms-isn',
    name: '2선 통신선 측정기 (산업용 직렬 통신용 · BMS_ISN)',
    shortName: '2선 통신선 측정기',
    sizeMm: '80 × 55 mm',
    panelNote: '판넬 2 (2층 · 외주 실장 SMT+THT · M3 스페이서 15 mm)',
    specIds: 'I4, I5',
    summary: '배터리 관리 장치의 2선 통신(CAN · RS-485)에 실린 공통모드 잡음을 측정합니다. 100 nF 커패시터 선행 결합과 1 µF 직류 차단으로 RS-485 직류 버스 부하 60 Ω을 그대로 보존합니다.',
    glbId: 'bms-isn',
    glbPath: 'models/bms-isn.glb (hw/isn/bms_isn/bms_isn.kicad_pcb)',
    fallbackW: 80,
    fallbackD: 55,
    defaultCamera: { pos: [7.5, 9.5, 11.2], target: [0, 1.6, 0] },
    blocks: [
      { id: 'bms-ports', name: '양단 2선 나사 단자대', role: '시험 대상(왼쪽)과 보조 장비(오른쪽)의 2선 통신선을 연결합니다.', camera: { pos: [0, 8.2, 8.8], target: [0, 1.6, 0] } },
      { id: 'bms-chokes', name: '직렬 2단 공통모드 초크', role: '100 µH와 2.2 mH 초크로 보조 장비 측 외부 노이즈를 막습니다.', camera: { pos: [3.2, 6.2, 5.2], target: [1.0, 1.7, 0] } },
      { id: 'bms-tap', name: '150 Ω 분배망 · 직류 차단 출력', role: '402 Ω ×4 분배망과 이중 직류 차단(100 nF + 1 µF)으로 50 Ω SMA에 출력합니다.', camera: { pos: [-2.4, 6.0, 6.4], target: [-1.4, 1.7, 1.4] } }
    ],
    single: {
      glbId: 'bms-isn',
      widthMm: 80,
      heightMm: 55,
      holeInsetMm: 5.0,
      boardInfo: {
        id: 'bms-isn-pcb',
        name: '2선 통신선 측정 보드 (BMS_ISN · KiCad 실물)',
        role: '80 × 55 mm 2층 기판입니다. 하단 전체 구리 접지면에 공통 노드 아래 킵아웃을 두고 15 mm M3 스페이서로 띄웠습니다.',
        caution: 'RS-485/CAN 순수 통신선 전용 (전원 중첩 금지 · 기준판 M3 스페이서 ≥ 15 mm)'
      },
      partMap: {
        'C1': { id: 'bms-c1', name: '선 A 직류 차단 커패시터 (C1 · 100 nF 100 V)', role: 'RS-485 직류 부하가 60 Ω 밑으로 내려가지 않도록 분배망 앞단에서 직류를 막습니다.', blockId: 'bms-tap' },
        'C2': { id: 'bms-c2', name: '선 B 직류 차단 커패시터 (C2 · 100 nF 100 V)', role: '선 A와 대칭으로 직류를 차단하고 150 kHz~30 MHz 고주파만 통과시킵니다.', blockId: 'bms-tap' },
        'C3': { id: 'bms-c3', name: '출력 직류 차단 커패시터 (C3 · 1 µF 100 V)', role: '공통 노드와 50 Ω SMA 단자 사이에서 수신기 측을 이중으로 직류 차단합니다.', blockId: 'bms-tap' },
        'R1': { id: 'bms-r1', name: '정밀 분배 저항 R1 (402 Ω 0.1%)', role: 'R2와 병렬로 201 Ω을 만들어 규격 150 Ω 공통모드 임피던스를 맞춥니다.', blockId: 'bms-tap' },
        'R2': { id: 'bms-r2', name: '정밀 분배 저항 R2 (402 Ω 0.1%)', role: 'R1과 병렬로 201 Ω 분배 경로를 구성합니다.', blockId: 'bms-tap' },
        'R3': { id: 'bms-r3', name: '정밀 분배 저항 R3 (402 Ω 0.1%)', role: 'R4와 병렬로 반대쪽 선의 201 Ω 분배 경로를 구성합니다.', blockId: 'bms-tap' },
        'R4': { id: 'bms-r4', name: '정밀 분배 저항 R4 (402 Ω 0.1%)', role: 'R3과 병렬로 대칭 201 Ω 임피던스를 유지합니다.', blockId: 'bms-tap' }
      },
      hitZones: [
        { id: 'zone-bms-eut', blockId: 'bms-ports', name: '시험 대상 측 2선 단자대 (J1)', role: '왼쪽 보드 끝에 위치한 5.08 mm 2핀 나사 단자대입니다. CAN_H/L 또는 RS-485 A/B를 연결합니다.', caution: '극성(H/A, L/B)을 확인해 연결하세요.', xMm: -33, zMm: 0, wMm: 14, dMm: 22, hMm: 6, color: 0x197d71 },
        { id: 'zone-bms-ae', blockId: 'bms-ports', name: '보조 장비 측 2선 단자대 (J2)', role: '오른쪽 보드 끝에 위치한 5.08 mm 2핀 나사 단자대입니다. 반대편 통신 장비를 연결합니다.', xMm: 33, zMm: 0, wMm: 14, dMm: 22, hMm: 6, color: 0x197d71 },
        { id: 'zone-bms-chokes', blockId: 'bms-chokes', name: '직렬 2단 공통모드 초크 구역 (L1 · L2)', role: '고주파 100 µH(L1) + 저주파 2.2 mH(L2) 초크가 외부 공통모드 노이즈를 막습니다. 비교 시험용 0 Ω 우회 패드 4곳이 있습니다.', caution: 'TDK L1 정격 150 mA 이하 순수 신호선 전용입니다.', xMm: 11, zMm: 0, wMm: 28, dMm: 30, hMm: 7, color: 0x577c96 },
        { id: 'zone-bms-tap', blockId: 'bms-tap', name: '150 Ω 분배망 · 50 Ω SMA 출력 (J3)', role: '100 nF ×2 + 402 Ω ×4 + 1 µF 직류 차단을 거쳐 아래쪽 50 Ω SMA로 출력합니다.', caution: '직류 부하 60.0 Ω 유지 (RS-485 ≥ 54 Ω 충족).', xMm: -14, zMm: 10, wMm: 22, dMm: 34, hMm: 5, color: 0xcf752d }
      ]
    }
  });

  // 2) Limiter2 (38 x 55 mm)
  registerGlbProduct({
    id: 'limiter',
    name: '외장 리미터 (순간 과전압 보호 보드 · Limiter2)',
    shortName: '외장 리미터',
    sizeMm: '38 × 55 mm (×2장 제작)',
    panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · Claude 검토 통과)',
    specIds: 'S1',
    summary: '강한 순간 과전압이 들어올 때 1차 가스 방전관, 2단 9 dB 전력 감쇠기, 3단 고속 다이오드 클램프로 분석기(LibreVNA) 입력을 보호합니다. 전원선 측정기(LISN)에는 겹쳐 쓰지 않습니다.',
    glbId: 'limiter',
    glbPath: 'models/limiter.glb (hw/fixtures/limiter2/limiter2.kicad_pcb)',
    fallbackW: 38,
    fallbackD: 55,
    defaultCamera: { pos: [6.0, 8.0, 9.2], target: [0, 1.6, 0] },
    blocks: [
      { id: 'lim-gdt', name: '1차 가스 방전관 · 직류 차단', role: '입력 SMA 뒤의 가스 방전관과 250 V 커패시터로 서지와 직류를 1차 차단합니다.', camera: { pos: [3.2, 5.2, 4.4], target: [0, 1.7, -1.6] } },
      { id: 'lim-pad', name: '2단 9 dB 2 W 감쇠기', role: '6 dB + 3 dB 2512 2 W 저항으로 에너지를 안전하게 줄입니다.', camera: { pos: [3.6, 5.2, 4.6], target: [0, 1.7, 0.2] } },
      { id: 'lim-clamp', name: '다단 다이오드 클램프 · 출력', role: 'BAV99·BAS70-04·NUP2114 3단 클램프로 잔류 피크를 제한합니다.', camera: { pos: [3.2, 5.2, 5.8], target: [0, 1.7, 1.8] } }
    ],
    single: {
      glbId: 'limiter',
      widthMm: 38,
      heightMm: 55,
      holeInsetMm: 4.0,
      boardInfo: {
        id: 'limiter-pcb',
        name: '외장 리미터 보드 (Limiter2 · KiCad 실물)',
        role: '38 × 55 mm 2층 기판입니다. 앞뒷면 실크스크린에 "증폭기 직결 금지" 경고가 인쇄되어 있습니다.',
        caution: '증폭기 직결 금지 · LISN 출력에 겹쳐 쓰지 않음 · 기준판 M3 스페이서 ≥ 15 mm'
      },
      hitZones: [
        { id: 'zone-lim-gdt', blockId: 'lim-gdt', name: '입력 SMA · 가스 방전관 · 250 V 직류 차단', role: '위쪽 입력 SMA(J1), 90 V 가스 방전관(GDT), 0.1 µF 250 V 커패시터 구역입니다.', caution: '초기 과도 피크는 반드시 40 dB 감쇠기와 50 Ω 더미로 먼저 확인하세요.', xMm: 0, zMm: -17, wMm: 26, dMm: 16, hMm: 4.5, color: 0xcf752d },
        { id: 'zone-lim-pad', blockId: 'lim-pad', name: '2단 9 dB 2 W 전력 감쇠기 (6 dB + 3 dB)', role: '2512 2 W 저항으로 8.98 dB를 감쇠하며 반사손실 51.2 dB를 유지합니다.', xMm: 0, zMm: 0, wMm: 26, dMm: 18, hMm: 4.0, color: 0x197d71 },
        { id: 'zone-lim-clamp', blockId: 'lim-clamp', name: '3단 고속 다이오드 클램프 · 출력 SMA (J2)', role: 'BAV99, BAS70-04, NUP2114 3단 클램프와 출력 250 V 직류 차단, 아래쪽 50 Ω SMA(J2)입니다.', caution: '증폭기 직결 금지 (앞뒷면 실크 인쇄).', xMm: 0, zMm: 17, wMm: 26, dMm: 16, hMm: 4.0, color: 0x577c96 }
      ]
    }
  });

  // 3) IEC100_Term (65 x 100 mm)
  registerGlbProduct({
    id: 'iec100',
    name: '감쇠기 포함 IEC100 보드 (20 dB ×2 감쇠기 · 종단 통합)',
    shortName: 'IEC100·감쇠기 보드',
    sizeMm: '65 × 100 mm',
    panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · Claude 검토 통과)',
    specIds: 'S1, I4, S3',
    summary: '처음 안전 확인에 쓰는 20 dB 2 W 감쇠기 2구간(직렬 시 40.35 dB)과 50 Ω 4 W 시험용 부하, IEC 100 Ω 기준 종단, 250 V 직류 차단기를 한 보드에 통합했습니다.',
    glbId: 'iec100',
    glbPath: 'models/iec100.glb (hw/fixtures/iec100_term/iec100_term.kicad_pcb)',
    fallbackW: 65,
    fallbackD: 100,
    defaultCamera: { pos: [9.0, 11.2, 13.0], target: [0, 1.6, 0] },
    blocks: [
      { id: 'iec-atten-a', name: '1구간 20 dB 2 W 감쇠기', role: '상단 대칭 20.17 dB 파이(Π)형 감쇠기(120 Ω ×2 ∥ + 249 Ω + 120 Ω ×2 ∥)입니다.', camera: { pos: [4.6, 6.2, 4.2], target: [0, 1.7, -3.2] } },
      { id: 'iec-atten-b', name: '2구간 20 dB 2 W 감쇠기 (직렬 40 dB)', role: '중앙 구간을 1구간과 직렬로 이으면 40.35 dB가 되어 2 W 입력에서도 분석기 한도 이하를 지킵니다.', camera: { pos: [4.8, 6.4, 5.4], target: [0, 1.7, -0.3] } },
      { id: 'iec-term', name: '50 Ω 4 W 더미 · IEC 100 Ω · 직류 차단', role: '하단에 50 Ω 4 W 시험용 부하, IEC 100 Ω 종단, 250 V 직류 차단기가 모여 있습니다.', camera: { pos: [4.8, 6.4, 8.4], target: [0, 1.7, 2.7] } }
    ],
    single: {
      glbId: 'iec100',
      widthMm: 65,
      heightMm: 100,
      holeInsetMm: 4.5,
      boardInfo: {
        id: 'iec100-pcb',
        name: '감쇠기 통합 IEC100 보드 (IEC100_Term · KiCad 실물)',
        role: '65 × 100 mm 2층 기판입니다. 구간 사이 이중 접지 비아 실드 펜스로 40 dB 격리를 지킵니다.',
        caution: '2 W 연속 입력 시에도 1 oz/2 oz 모두 열 여유 충족 · 기준판 M3 스페이서 ≥ 15 mm'
      },
      hitZones: [
        { id: 'zone-iec-a', blockId: 'iec-atten-a', name: '1구간 20 dB 2 W 감쇠기 (ATTEN-A · J1 ↔ J2)', role: '2512 2 W 저항 5개로 구성한 20.17 dB 감쇠기입니다. 2 W 입력 시 최대 온도 62 °C(2 oz)로 안전합니다.', xMm: 0, zMm: -32, wMm: 56, dMm: 22, hMm: 4.0, color: 0x197d71 },
        { id: 'zone-iec-b', blockId: 'iec-atten-b', name: '2구간 20 dB 2 W 감쇠기 (ATTEN-B · J3 ↔ J4)', role: '1구간과 동축 케이블로 직렬 연결해 40.35 dB(전력 1만분의 1) 감쇠를 만듭니다.', caution: 'LISN 처음 연결 안전 확인 시 이 2개 구간을 직렬로 사용합니다.', xMm: 0, zMm: -3, wMm: 56, dMm: 24, hMm: 4.0, color: 0xcf752d },
        { id: 'zone-iec-term', blockId: 'iec-term', name: '50 Ω 4 W 더미 · IEC 100 Ω 종단 · 250 V 직류 차단', role: 'J5(50 Ω 4 W 시험 부하), J6/J9(IEC 100 Ω 기준 종단), J7↔J8(0.1 µF 250 V 직류 차단기) 구역입니다.', xMm: 0, zMm: 28, wMm: 56, dMm: 30, hMm: 5.5, color: 0x577c96 }
      ]
    }
  });

  // 4) CoilJig (75 x 40 mm)
  registerGlbProduct({
    id: 'coil-jig',
    name: '코일 측정 지그 (공심 코일 유도 용량 확인 · CoilJig)',
    shortName: '코일 측정 지그',
    sizeMm: '75 × 40 mm',
    panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · Claude 검토 통과)',
    specIds: 'S2',
    summary: '전원선 측정기(LISN)에 들어갈 2.5 µH 공심 코일을 직접 감은 뒤 유도 용량(2.25–2.75 µH)과 자기 공진 주파수(≥ 120 MHz)를 확인하는 전용 지그입니다.',
    glbId: 'coil-jig',
    glbPath: 'models/coil-jig.glb (hw/fixtures/coil_jig/coil_jig.kicad_pcb)',
    fallbackW: 75,
    fallbackD: 40,
    defaultCamera: { pos: [6.8, 8.2, 9.6], target: [0, 1.6, 0] },
    blocks: [
      { id: 'coil-cradle', name: '48 × 26 mm 공심 코일 거치대', role: '직경 20 mm 공심 코일을 얹어 2포트 통과 또는 1포트 반사로 유도 용량을 잽니다.', camera: { pos: [3.2, 5.8, 5.8], target: [0, 1.7, -0.4] } },
      { id: 'coil-cal', name: '하단 OSL · Thru 교정 구역', role: '개방·단락·50 Ω 정밀 부하·직결 패드로 분석기 기준면을 먼저 맞춥니다.', camera: { pos: [2.8, 5.2, 6.2], target: [0, 1.7, 1.2] } }
    ],
    single: {
      glbId: 'coil-jig',
      widthMm: 75,
      heightMm: 40,
      holeInsetMm: 4.0,
      boardInfo: {
        id: 'coil-jig-pcb',
        name: '코일 측정 지그 (CoilJig · KiCad 실물)',
        role: '75 × 40 mm 2층 기판입니다. 상단에 공심 코일 거치대, 하단에 OSL/Thru 기준면 교정 구역을 배치했습니다.',
        caution: '공심 코일은 2.5 µH ±10% 및 자기 공진 ≥ 120 MHz 확인 후 LISN에 장착 · 기준판 M3 스페이서 ≥ 15 mm'
      },
      partMap: {
        'R1': { id: 'coil-r1', name: '50 Ω 교정 부하 저항 R1 (100 Ω 0.1%)', role: 'R2와 병렬로 정확한 50.0 Ω 교정 기준 부하를 만듭니다.', blockId: 'coil-cal' },
        'R2': { id: 'coil-r2', name: '50 Ω 교정 부하 저항 R2 (100 Ω 0.1%)', role: 'R1과 병렬로 50.0 Ω 교정 기준을 구성합니다.', blockId: 'coil-cal' }
      },
      hitZones: [
        { id: 'zone-coil-cradle', blockId: 'coil-cradle', name: '공심 코일 거치대 (48 × 26 mm · J1 ↔ J2)', role: '42 mm 외측 Ø1.8 mm 구멍과 30 mm 내측 패드로 30–43 mm 길이의 Ø20 mm 공심 코일을 안정적으로 고정해 측정합니다.', xMm: 0, zMm: -4, wMm: 62, dMm: 22, hMm: 4.5, color: 0x197d71 },
        { id: 'zone-coil-cal', blockId: 'coil-cal', name: '하단 OSL · Thru 교정 스트립', role: 'Open, Short, 50.0 Ω(100 Ω 0.1% ×2 병렬), Thru 4가지 기준 패턴으로 측정 전 기준면을 보정합니다.', xMm: 0, zMm: 12, wMm: 56, dMm: 10, hMm: 3.5, color: 0xcf752d }
      ]
    }
  });

  // 5) balun-cal (Panel 2 real KiCad GLBs: lpad 45x60 + osl 90x55, plus Panel 1 Balun2P/SOLT_100R pre-design examples)
  registerGlbProduct({
    id: 'balun-cal',
    name: '발룬·교정 보드 (판넬 2 L-패드·OSL 실물 + 판넬 1 발룬·SOLT 예정)',
    shortName: '발룬·교정 보드',
    sizeMm: '45 × 60 + 90 × 55 mm (판넬 2 실물) · 80 × 55 mm ×2 (판넬 1 예정)',
    panelNote: '판넬 2 지그 2종 KiCad 실물(Claude 검토 통과) · 판넬 1 발룬/SOLT 설계 전',
    specIds: 'L2, I4, S3',
    summary: '앞쪽 2장은 판넬 2에서 먼저 제작하는 150↔50 Ω L-패드와 OSL·스타 분배기(KiCad 실물 · Claude 검토 통과)입니다. 뒤쪽 2장은 12월 말 판넬 1(4층)에서 설계할 1:2 발룬과 100 Ω 교정 보드의 크기 예시입니다.',
    glbId: 'osl',
    glbPath: 'models/lpad.glb + models/osl.glb (판넬 2 실물)',
    fallbackW: 160,
    fallbackD: 120,
    defaultCamera: { pos: [11.5, 14.5, 19.5], target: [0, 1.6, -1.0] },
    blocks: [
      { id: 'cal-lpad', name: '150↔50 Ω L-패드 2채널 (KiCad 실물)', role: '통신선 측정기(150 Ω)와 분석기(50 Ω)의 임피던스를 최소 손실(9.98 dB)로 맞춥니다.', camera: { pos: [-5.5, 7.2, 9.6], target: [-5.2, 1.7, 2.6] } },
      { id: 'cal-osl', name: 'OSL 기준면 · 스타 분배기 (KiCad 실물)', role: '바나나·랜 교정단과 3포트 50 Ω 저항 분배기(−6.12 dB)를 한 보드에 담았습니다.', camera: { pos: [5.5, 8.2, 10.6], target: [2.8, 1.7, 2.6] } },
      { id: 'cal-panel1', name: '판넬 1 발룬 · SOLT 100 Ω (설계 전)', role: '12월 말 판넬 1(4층)에 포함할 차동 변환·교정 보드 2종의 크기 예시입니다.', camera: { pos: [0, 10.5, 6.2], target: [0, 1.6, -4.6] } }
    ],
    multi: {
      id: 'balun-cal',
      plateWMm: 240,
      plateDMm: 195,
      note: '앞쪽 2종(L-패드·OSL)은 KiCad 실물(Claude 검토 통과), 뒤쪽 2종(Balun2P·SOLT_100R)은 판넬 1 설계 전 형태 예시입니다.',
      boards: [
        {
          glbId: 'lpad',
          widthMm: 45,
          heightMm: 60,
          holeInsetMm: 4.0,
          offsetXMm: -52,
          offsetZMm: 26,
          boardInfo: {
            id: 'cal-lpad-pcb',
            name: '150 ↔ 50 Ω L-패드 2채널 (150_50_LPad_x2 · KiCad 실물)',
            role: '45 × 60 mm 2층 기판입니다. 삽입손실 9.98 dB, 반사손실 57.7 / 63.1 dB로 정합합니다.',
            caution: 'Claude 독립 검토 통과 · 기준판 M3 스페이서 ≥ 15 mm',
            blockId: 'cal-lpad'
          },
          hitZones: [
            { id: 'zone-cal-lpad', blockId: 'cal-lpad', name: '150 ↔ 50 Ω L-패드 2채널 (KiCad 실물)', role: '위·아래 2채널 대칭 구성(150∥680 Ω 직렬, 75∥330 Ω 병렬)으로 150 Ω ↔ 50 Ω 변환을 수행합니다.', caution: '기준판 M3 스페이서 ≥ 15 mm', xMm: 0, zMm: 0, wMm: 36, dMm: 48, hMm: 4.5, color: 0x197d71 }
          ]
        },
        {
          glbId: 'osl',
          widthMm: 90,
          heightMm: 55,
          holeInsetMm: 4.5,
          offsetXMm: 28,
          offsetZMm: 26,
          boardInfo: {
            id: 'cal-osl-pcb',
            name: 'OSL 기준면 · 50 Ω 스타 분배기 (OSL_StarJig · KiCad 실물)',
            role: '90 × 55 mm 2층 기판입니다. 왼쪽에 바나나·RJ45 교정단, 오른쪽에 3포트 17.4 Ω 스타 분배기를 배치했습니다.',
            caution: '바나나 잭 하단 너트 확보를 위해 기준판 M3 스페이서 ≥ 15 mm 필수',
            blockId: 'cal-osl'
          },
          hitZones: [
            { id: 'zone-cal-osl-left', blockId: 'cal-osl', name: '바나나 · RJ45 OSL 교정단 (OSL_StarJig 좌측)', role: 'LISN 바나나 잭(50/150 Ω/단락)과 이더넷 RJ45 8선 공통모드 단락 기준면을 제공합니다.', caution: '바나나 잭 하단 너트용 15 mm 스페이서 필수.', xMm: -20, zMm: 0, wMm: 40, dMm: 44, hMm: 5.5, color: 0xcf752d },
            { id: 'zone-cal-osl-right', blockId: 'cal-osl', name: '3포트 50 Ω 저항성 스타 분배기 (OSL_StarJig 우측)', role: '34.8 Ω ×2 병렬(17.40 Ω/암) 3포트로 신호를 −6.12 dB 균등 분배합니다.', xMm: 24, zMm: 0, wMm: 36, dMm: 44, hMm: 4.5, color: 0x197d71 }
          ]
        }
      ],
      plannedBoards: [
        {
          id: 'cal-balun2p-planned',
          name: '1:2 차동 변환 보드 (Balun2P · 판넬 1 설계 전)',
          role: '80 × 55 mm 4층 기판 예정입니다. 50 Ω 불평형과 100 Ω 차동 선로를 변환합니다.',
          caution: '판넬 1(12월 말 발송) — 아직 설계 전 형태 예시입니다.',
          blockId: 'cal-panel1',
          wMm: 80,
          dMm: 55,
          offsetXMm: -46,
          offsetZMm: -46,
          silkTitle: 'BALUN 1:2 (예정)'
        },
        {
          id: 'cal-solt100-planned',
          name: '100 Ω 차동 교정 보드 (SOLT_100R · 판넬 1 설계 전)',
          role: '80 × 55 mm 4층 기판 예정입니다. 100 Ω 차동 선로의 Open/Short/Load/2x-Thru 교정을 맡습니다.',
          caution: '판넬 1(12월 말 발송) — 아직 설계 전 형태 예시입니다.',
          blockId: 'cal-panel1',
          wMm: 80,
          dMm: 55,
          offsetXMm: 46,
          offsetZMm: -46,
          silkTitle: 'SOLT 100Ω (예정)'
        }
      ]
    }
  });

  /* ==========================================================================
   * 7. LISN 및 통합 ISN_T8 실물 KiCad GLB 설정 (window.GUIDE3D_KICAD_CONFIGS)
   *    app.js가 GLB가 존재할 때 기본으로 실물을 표시하고, 원하면 예시 모형으로 전환 가능
   * ========================================================================== */
  window.GUIDE3D_KICAD_CONFIGS['lisn'] = {
    glbId: 'lisn',
    widthMm: 175,
    heightMm: 125,
    holeInsetMm: 5.0,
    plateWMm: 260,
    plateDMm: 205,
    boardInfo: {
      id: 'lisn-kicad-pcb',
      name: '전원선 노이즈 측정 보드 (LISN_MAIN · KiCad 2차 검토본 실물)',
      role: '175 × 125 mm 2층 기판입니다. 현재 +선·−선 개별 선택 릴레이와 16핀 제어 헤더 재작업을 반영 중이며, 여기서는 2차 검토 통과본 KiCad 실물을 보여 줍니다.',
      caution: '재작업 중 · 최대 직류 60 V / 2.5 A · 기준판 M3 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보)'
    },
    partMap: {
      'U1': { id: 'lisn-k-u1', name: '역전압 차단 제어기 (U1 · LTC4359)', role: '입력 극성이 바뀌면 전력 트랜지스터를 끊어 보드를 보호합니다.', blockId: 'lisn-protect' },
      'Q1': { id: 'lisn-k-q1', name: '150 V 역전압 차단 트랜지스터 (Q1 · IRFR4615)', role: '60 V 서지 여유를 가진 역극성 보호용 트랜지스터입니다.', blockId: 'lisn-protect' },
      'D1': { id: 'lisn-k-d1', name: '양방향 과전압 보호 소자 (D1 · SMCJ60CA)', role: '입력 전원선의 순간 과전압을 제한합니다.', blockId: 'lisn-protect' },
      'U2': { id: 'lisn-k-u2', name: '고전압 전류 증폭기 (U2 · INA241A3)', role: '20 mΩ 감지 저항 양단 전압을 50배 키워 제어 보드로 보냅니다.', blockId: 'lisn-sense' },
      'TH1': { id: 'lisn-k-th1', name: '공심 코일 옆 온도 센서 (TH1 · 10 kΩ NTC)', role: '공심 코일 근처 온도를 읽어 과열을 감시합니다.', blockId: 'lisn-sense' },
      'TH2': { id: 'lisn-k-th2', name: '45 µH 인덕터 옆 온도 센서 (TH2 · 10 kΩ NTC)', role: '전원 인덕터 뱅크 근처 온도를 감시합니다.', blockId: 'lisn-sense' }
    },
    hitZones: [
      { id: 'kzone-lisn-protect', blockId: 'lisn-protect', name: '60 V 입력 보호 · 역전압 차단 블록', role: '왼쪽 앞쪽 전원 입력(바나나·나사 단자), 5 A 퓨즈, SMCJ60CA 과전압 보호, LTC4359+IRFR4615 역전압 차단 구역입니다.', caution: '직류 60 V / 2.5 A 이하 (1월 시험은 24 V)', xMm: -62, zMm: 28, wMm: 46, dMm: 62, hMm: 6, color: 0xcf752d },
      { id: 'kzone-lisn-sense', blockId: 'lisn-sense', name: '전압 · 전류 · 온도 계측 및 제어 헤더 블록', role: '왼쪽 뒤쪽 INA241A3 전류 증폭기, 22:1 전압 분배기, 온도 센서, 제어 보드 연결 헤더 구역입니다.', caution: '재작업 중: 제어 헤더를 12핀에서 16핀(2×8)으로 확장 중입니다.', xMm: -68, zMm: -28, wMm: 34, dMm: 44, hMm: 5, color: 0x577c96 },
      { id: 'kzone-lisn-inductor', blockId: 'lisn-inductor', name: '5 µH / 50 µH 인덕터 전환 · 공심 코일 블록', role: '45 µH 전원 인덕터 뱅크(15 µH ×6), 8핀 모드 릴레이(G2RL-1-E ×2), 오른쪽 직교 공심 코일 4자리 구역입니다.', caution: '0.1 A 초과 또는 센서 이상 시 모드 전환 금지', xMm: 18, zMm: -14, wMm: 114, dMm: 74, hMm: 9, color: 0x197d71 },
      { id: 'kzone-lisn-hybrid', blockId: 'lisn-hybrid', name: '공통·차동모드 분리 및 50 Ω 측정 출력 블록', role: '하이브리드 변압기 2개, HF3 고주파 릴레이, 내장 리미터, 앞쪽 50 Ω SMA 출력 구역입니다.', caution: '재작업 중: +선·−선 개별 선택용 릴레이 3개 추가 반영 중입니다.', xMm: 18, zMm: 42, wMm: 48, dMm: 38, hMm: 6, color: 0x197d71 }
    ]
  };

  window.GUIDE3D_KICAD_CONFIGS['isn-t8'] = {
    glbId: 'isn-t8',
    widthMm: 145,
    heightMm: 100,
    holeInsetMm: 5.0,
    plateWMm: 230,
    plateDMm: 180,
    boardInfo: {
      id: 'isn-t8-kicad-pcb',
      name: '통합 이더넷 측정 보드 (ISN_T8 · KiCad 실물)',
      role: '145 × 100 mm 2층 기판입니다. 보드 1장으로 4쌍(1기가비트)과 2쌍(100메가비트 · 크레인용)을 PC 제어로 전환합니다.',
      caution: '이더넷 전원 공급(PoE) 금지 · 무전원 기본값 = 2쌍 모드 · 기준판 M3 스페이서 ≥ 15 mm'
    },
    hitZones: [
      { id: 'kzone-isn-eut', blockId: 'isn-connectors', name: '시험 대상 측 접속 단자 (랜 포트 · 8선 나사 단자 · 실드)', role: '위쪽 가장자리에 차폐 RJ45, 4극 나사 단자 ×2, 2극 실드 단자와 대칭 0 Ω 선택 링크가 놓여 있습니다.', caution: 'PoE 금지 — 데이터 신호만 연결하세요.', xMm: 2, zMm: -41, wMm: 106, dMm: 16, hMm: 6, color: 0x197d71 },
      { id: 'kzone-isn-ae', blockId: 'isn-connectors', name: '보조 장비 측 접속 단자 (랜 포트 · 8선 나사 단자 · 실드)', role: '아래쪽 가장자리에 제어반 PC·스위치 연결용 RJ45, 8선 나사 단자, 실드 단자가 대칭 배치되어 있습니다.', caution: 'PoE 금지 — 데이터 신호만 연결하세요.', xMm: 2, zMm: 41, wMm: 106, dMm: 16, hMm: 6, color: 0x197d71 },
      { id: 'kzone-isn-net', blockId: 'isn-network', name: '150 Ω 저항망 + 4쌍·2쌍 PC 전환 릴레이 (IM03GR ×4)', role: '0.1% 정밀 402 Ω 저항 16개와 소형 2극 신호 릴레이 4개로 4쌍/2쌍 모드 모두 150.5 Ω · 9.57 dB를 유지합니다.', caution: '무전원/초기 상태는 안전한 2쌍 모드입니다.', xMm: 0, zMm: -5, wMm: 82, dMm: 34, hMm: 5.5, color: 0xcf752d },
      { id: 'kzone-isn-choke', blockId: 'isn-choke', name: '보조 장비 측 4쌍 공통모드 초크 (744272222 ×4)', role: '2.2 mH 공통모드 초크 4개가 보조 장비 측 외부 노이즈를 차단하며, 0 Ω 비교 시험 우회 자리를 함께 둡니다.', xMm: 0, zMm: 21, wMm: 82, dMm: 16, hMm: 6, color: 0x577c96 },
      { id: 'kzone-isn-relay', blockId: 'isn-shield-relay', name: '데이터선·실드 고주파 릴레이 · 제어 헤더 · 50 Ω SMA 출력', role: '오른쪽 구역의 G6K-2F-RF 고주파 릴레이 2개, 제어 보드 연결 헤더, 50 Ω SMA 측정 출력 단자입니다.', caution: '반드시 고주파 신호가 꺼진 상태에서 모드를 전환하세요.', xMm: 55, zMm: 5, wMm: 34, dMm: 48, hMm: 6.5, color: 0x197d71 }
    ]
  };
})();
