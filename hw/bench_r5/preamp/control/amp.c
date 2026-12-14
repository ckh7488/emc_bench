/* Portable STM32F072 control core. Illustrative qualification windows and times only.
   Do not infer RF level, relay state, USB authorization or dummy presence from these outputs. */
#include "amp.h"
static void go(struct AmpState *s, enum AmpStage stage, uint32_t now) {
    s->stage=stage;
    s->since=now;
}
void amp_reset(struct AmpState *s, uint32_t now) {
    go(s,BYPASS,now);
    s->last_request=true;
    s->last_clear=true;
    s->stop_pending=false;
}
static bool bias_ok(struct AmpInputs a) {
    if (a.v9 < 8350 || a.v9 > 8900 || a.post < 4100 || a.post > 6000) return false;
    /* 47-ohm sense and 133-kohm divider. Numerator mV divided by ohms gives mA. */
    const int32_t current_uA=(a.v9-a.post)*1000/47 - a.post*1000/133000;
    return current_uA>=64000 && current_uA<=90000;
}
uint32_t amp_step(struct AmpState *s, struct AmpInputs a, uint32_t now) {
    const bool new_request=a.request && !s->last_request;
    const uint32_t t=now - s->since;
    const bool source=a.usb_power_ok && a.adc_fresh && a.v5>=4200 && a.v5<=5300;
    const bool boost_ok=a.boost>=9500 && a.boost<=10500;
    const bool online=source && a.bench_ready && !a.emergency;
    const bool new_clear=a.clear && !s->last_clear;
    s->last_request=a.request;
    s->last_clear=a.clear;
    const bool discharged=a.boost<=1000 && a.v9<=1000 && a.post<=1000;
    const bool invalid=a.v5<4200 || a.v5>5300 || a.boost<0 || a.boost>10500 ||
        a.v9<0 || a.v9>8900 || a.post<0 || a.post>6000 ||
        (int64_t)a.v9-(int64_t)a.post>4240;
    if (s->stage==AMP && a.stop) s->stop_pending=true;
    if (s->stage!=AMP) s->stop_pending=false;
    /* Absolute limits apply on both edges and while clearing a latched fault. */
    if (a.emergency || (a.adc_fresh && invalid) ||
        (s->stage!=BYPASS && s->stage!=TRIP && !online)) go(s,TRIP,now);
    else if (s->stage>=BIAS_WAIT && s->stage<=BIAS_OFF && !boost_ok) go(s,TRIP,now);
    else if ((s->stage==AMP || s->stage==RELAY_WAIT || s->stage==RELAY_OFF) &&
             !bias_ok(a)) go(s,TRIP,now);
    else if (s->stage>=SWITCH_WAIT && s->stage<=AMP &&
             (a.stop || s->stop_pending) && !a.measuring) {
        /* Abort without energizing any previously off rail. */
        if (s->stage==SWITCH_WAIT) go(s,BYPASS,now);
        else if (s->stage==BOOST_WAIT) go(s,BOOST_OFF,now);
        else if (s->stage==BIAS_WAIT) go(s,BIAS_OFF,now);
        else go(s,RELAY_OFF,now);
    }
    else if (s->stage>=SWITCH_WAIT && s->stage<=RELAY_WAIT && a.measuring) go(s,TRIP,now);
    else if (s->stage>=SWITCH_WAIT && s->stage<=RELAY_WAIT && t>500) go(s,TRIP,now);
    else switch(s->stage) {
        case BYPASS:
            if (online && discharged && new_request && !a.measuring && !a.stop && !a.clear) go(s,SWITCH_WAIT,now);
            break;
        case SWITCH_WAIT: /* VSW has no ADC. Apply an explicit dwell. */
            if (t>=20) go(s,BOOST_WAIT,now);
            break;
        case BOOST_WAIT:
            if (t>=30 && boost_ok && a.rails_stable) go(s,BIAS_WAIT,now);
            break;
        case BIAS_WAIT:
            if (t>=50 && bias_ok(a) && a.rails_stable) go(s,RELAY_WAIT,now);
            break;
        case RELAY_WAIT:
            if (t>=30 && a.rails_stable) go(s,AMP,now);
            break;
        case AMP: break;
        case RELAY_OFF: if (t>=30) go(s,BIAS_OFF,now); break;
        case BIAS_OFF: if (t>=20) go(s,BOOST_OFF,now); break;
        case BOOST_OFF: if (t>=20) go(s,BYPASS,now); break;
        case TRIP:
            if (source && discharged && !a.stop && new_clear && !a.request && !a.measuring) go(s,BYPASS,now);
            break;
        default: go(s,TRIP,now); break;
    }
    const uint32_t boost=RF_POWER|BOOST_CMD;
    const uint32_t bias=boost|BIAS_EN;
    switch (s->stage) {
        case SWITCH_WAIT: case BOOST_OFF: return RF_POWER;
        case BOOST_WAIT: case BIAS_OFF: return boost;
        case BIAS_WAIT: case RELAY_OFF: return bias;
        case RELAY_WAIT: return bias|RELAY_EN;
        case AMP: return bias|RELAY_EN;
        case TRIP: return LED; /* One steady red LED, no normal indication. */
        default: return 0;
    }
}
