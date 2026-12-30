"""Shared controls for facility checks and annual interest sensitivity."""

from decimal import Decimal

import streamlit as st

from credit_review.service import MAX_FACILITY_BP

METHODS = {
    "Auto": "Auto",
    "E5": "Standard reading",
    "E6": "Check units and limits",
    "E7": "Indonesian filing",
}


def reading_method(key, selected="Auto", *, filing=False):
    """Keep specialist prompt choices out of the default analyst path."""
    choices = ("E7" if filing else "Auto", "E5", "E6")
    with st.expander("Advanced settings"):
        mode = st.radio(
            "Reading method",
            choices,
            index=choices.index(selected),
            format_func=METHODS.get,
            key=key,
        )
        st.caption(
            "Indonesian filing uses a local glossary and decimal conventions."
            if filing
            else "Auto starts with a standard reading. If verification fails on an eligible term, it retries once with explicit unit and limit checks."
        )
        st.caption(
            "All methods must match the source. Changing the method clears the previous reading."
        )
    return mode


def rate_control(key, initial, *, facility=False):
    """Synchronize drag, keyboard, exact entry and presets before recalculation."""
    maximum = MAX_FACILITY_BP if facility else 500
    state = st.session_state
    track, entry = key + "_range", key + "_exact"
    for widget in (track, entry):
        if widget not in state:
            state[widget] = initial

    def update(source):
        """Apply the same integer to both controls, including a reset to zero."""
        value = state[source] if isinstance(source, str) else source
        state[track] = state[entry] = value

    with st.container(key=f"rates_{maximum}_" + key, gap="small"):
        track_col, entry_col = st.columns([3, 1], vertical_alignment="center")
        track_col.slider(
            "Loan rate increase (bp)",
            0,
            maximum,
            step=1,
            format="%d bp",
            key=track,
            on_change=update,
            args=(track,),
        )
        ticks = range(0, maximum + 1, maximum // 4)
        track_col.html(
            '<div class="rate-scale" aria-hidden="true">'
            + "".join(
                f'<span style="left:{100 * value // maximum}%">{value}</span>' for value in ticks
            )
            + "</div>"
        )
        entry_col.number_input(
            "Exact increase (bp)",
            min_value=0,
            max_value=maximum,
            step=1,
            key=entry,
            on_change=update,
            args=(entry,),
        )
        with st.container(horizontal=True, gap="xxsmall", key="presets_" + key):
            for value in (0, 25, 50, 75, 100):
                st.button(
                    f"+{value} bp" if value else "Reset to 0",
                    key=f"{key}_preset_{value}",
                    on_click=update,
                    args=(value,),
                )
            if facility:
                st.button("Test limit (+48 bp)", key=key + "_limit", on_click=update, args=(48,))
        bp = state[track]
        st.caption(
            f"+{bp} bp adds {Decimal(bp) / 100:.2f} percentage points to the floating loan rate. "
            "This scenario does not track BI-Rate or the bank’s published base lending rate."
        )
    return bp


def scenario_result(packet, result):
    """Translate the exact covenant comparison into a cash amount and next action."""
    r = result
    margin = Decimal(r["projected_cash_margin"])
    service = Decimal(r["projected_service"])
    balance = Decimal(r["numerator"]) - service
    pricing = packet["pricing"]
    short = r["stress"] == "shortfall"
    label = "Projected shortfall" if short else "At minimum" if margin == 0 else "Within limit"
    color = "escalate" if short else "request" if margin == 0 else "continue"
    explanation = (
        f"Cash falls IDR {abs(margin):,.2f} million short of the {r['limit']}× covenant requirement."
        if short
        else "Cash exactly covers the covenant requirement."
        if margin == 0
        else f"Cash exceeds the covenant requirement by IDR {margin:,.2f} million."
    )
    st.html(
        f'<div class="scenario {color}"><strong>{label}</strong> {explanation} '
        f"Cash after scheduled payments is IDR {balance:,.2f} million. "
        "The current finding is unchanged.</div>"
    )
    if margin <= 0:
        st.write("Confirm the next reset date and request an updated cash forecast.")
    with st.expander("How the rate test works"):
        st.write(
            f"R1 assumes immediate repricing of IDR {int(pricing['average']):,} million for "
            f"{pricing['months']} months. Balance, principal and available cash stay fixed. "
            "There is no cap or floor. A fixed-rate loan would not reprice during its fixed period."
        )
        st.write(
            f"All amounts in IDR million. Scheduled payments move from {r['denominator']} to "
            f"{r['projected_service']}. Cash above the minimum equals {r['numerator']} − "
            f"{r['limit']} × {r['projected_service']} = {margin:,.2f}."
        )
        st.caption(
            "One basis point (bp) is 0.01 percentage point. The comparison uses unrounded amounts."
        )
