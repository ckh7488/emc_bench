"""Trim panel zone fills at mousebite keepouts with KiCad's polygon operations.

Run with KiCad's bundled Python. Source boards have independently validated
zone settings. The panel keeps their filled copper outside the new keepouts.
"""

import argparse

import pcbnew


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel_pcb")
    args = parser.parse_args()

    board = pcbnew.LoadBoard(args.panel_pcb)
    zones = list(board.Zones())
    cutouts = pcbnew.SHAPE_POLY_SET()
    for zone in zones:
        if zone.GetIsRuleArea() and zone.GetZoneName().startswith("Mousebite "):
            cutouts.BooleanAdd(zone.Outline())
    if cutouts.OutlineCount() == 0:
        raise ValueError("Missing mousebite copper keepouts")

    edited = 0
    for zone in zones:
        if zone.GetIsRuleArea():
            continue
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not zone.HasFilledPolysForLayer(layer):
                continue
            original = zone.GetFilledPolysList(layer)
            trimmed = pcbnew.SHAPE_POLY_SET(original)
            trimmed.BooleanSubtract(cutouts)
            if abs(original.Area() - trimmed.Area()) < 1.0:
                continue
            trimmed.Fracture()
            zone.SetFilledPolysList(layer, trimmed)
            edited += 1
    if not pcbnew.SaveBoard(args.panel_pcb, board):
        raise RuntimeError(f"Could not save {args.panel_pcb}")
    print(f"Applied the mousebite keepouts to {edited} zone layers")


if __name__ == "__main__":
    main()
