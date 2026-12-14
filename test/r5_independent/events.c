#include "amp.h"
#include <stdio.h>
static void tick(struct AmpState *s, struct AmpInputs a, unsigned t) {
    static const char *stages[] = {"BYPASS", "SWITCH_WAIT", "BOOST_WAIT", "BIAS_WAIT", "RELAY_WAIT",
                                   "AMP",    "RELAY_OFF",   "BIAS_OFF",   "BOOST_OFF", "TRIP"};
    unsigned out = amp_step(s, a, t);
    printf("%4u %11s %d%d%d%d led=%d stop=%d measure=%d boost=%d v9=%d post=%d\n", t,
           stages[s->stage], !!(out & RF_POWER), !!(out & BOOST_CMD), !!(out & BIAS_EN),
           !!(out & RELAY_EN), !!(out & LED), a.stop, a.measuring, a.boost, a.v9, a.post);
}
int main(void) {
    struct AmpInputs a = {0};
    struct AmpState s;
    amp_reset(&s, 0);
    a.usb_power_ok = a.adc_fresh = a.rails_stable = a.bench_ready = true;
    a.v5 = 5000;
    tick(&s, a, 0);
    a.request = true;
    tick(&s, a, 1);
    a.request = false;
    tick(&s, a, 21);
    a.boost = 10000;
    tick(&s, a, 51);
    a.v9 = 8632;
    a.post = 4890;
    tick(&s, a, 101);
    tick(&s, a, 131);
    for (int ev = 0; ev < 6; ev++) {
        struct AmpInputs b = a;
        struct AmpState x = s;
        printf("\n# %d\n", ev);
        if (ev == 0 || ev == 1 || ev == 2) {
            b.stop = true;
            tick(&x, b, 132);
            b.stop = false;
            if (ev == 1)
                b.boost = 11000;
            if (ev == 2)
                b.post = 2500;
            tick(&x, b, 133);
            tick(&x, b, 162);
            tick(&x, b, 182);
            tick(&x, b, 202);
        }
        if (ev == 3) {
            b.stop = b.measuring = true;
            tick(&x, b, 132);
            b.stop = false;
            tick(&x, b, 133);
            b.measuring = false;
            tick(&x, b, 256);
        }
        if (ev == 4) {
            b.boost = 11000;
            tick(&x, b, 132);
            b.clear = true;
            tick(&x, b, 133);
            b.clear = false;
            b.request = true;
            tick(&x, b, 134);
        }
        if (ev == 5) {
            b.emergency = true;
            tick(&x, b, 132);
        }
    }
    return 0;
}
