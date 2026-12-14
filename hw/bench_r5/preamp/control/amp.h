#ifndef PREAMP16_H
#define PREAMP16_H
#include <stdint.h>
#include <stdbool.h>
enum AmpStage {
    BYPASS, SWITCH_WAIT, BOOST_WAIT, BIAS_WAIT, RELAY_WAIT, AMP,
    RELAY_OFF, BIAS_OFF, BOOST_OFF, TRIP
};
enum AmpPin {
    RELAY_EN=1u<<0, RF_POWER=1u<<1, LED=1u<<2, BOOST_CMD=1u<<10, BIAS_EN=1u<<11,
    POWER_MASK=RELAY_EN|RF_POWER|BOOST_CMD|BIAS_EN
};
struct AmpState { enum AmpStage stage; uint32_t since; bool last_request, last_clear, stop_pending; };
struct AmpInputs {
    /* Host actions must be fresh. A held request on boot, disconnect or TRIP cannot restore gain. */
    bool request, stop, clear, measuring, emergency;
    /* bench_ready requires rated dummy, verified setup and bounded input. No RF detector on U1. */
    bool usb_power_ok, bench_ready, adc_fresh, rails_stable;
    /* Millivolts at TP5, TP4, TP2, TP3 after calibration. */
    int32_t v5, boost, v9, post;
};
void amp_reset(struct AmpState *s, uint32_t now_ms);
uint32_t amp_step(struct AmpState *s, struct AmpInputs in, uint32_t now_ms);
static inline uint32_t amp_bsrr(uint32_t high) {
    const uint32_t mask = POWER_MASK | LED;
    return (mask & high) | ((mask & ~high)<<16);
}
#endif
