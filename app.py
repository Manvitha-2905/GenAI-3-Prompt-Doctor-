"""
Prompt Doctor — Day 2 Afternoon Lab
Two-panel Streamlit app: prompt editor (left) | examiner verdict (right).
"""

import streamlit as st
from levels import LEVELS, DOMAINS, get_sample_input
from runner import run_prompt
from examiner import grade_prompt

st.set_page_config(page_title="Prompt Doctor", page_icon="🏥", layout="wide")

# ---------- session state ----------
_defaults = {
    "page": "domains",
    "domain": None,
    "level": 1,
    "passed": set(),
    "prompt": "",
    "verdict": None,
    "output": "",
    "error": None,
    "rev_count": 0,   # revision counter per level
    "temperature": 0.3,
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def get_lvl(n):
    return next((l for l in LEVELS if l["level"] == n), LEVELS[0])


# ---------- page 1: domain grid ----------
def page_domains():
    st.markdown("<h1 style='text-align:center;font-size:2.8rem;'>🏥 Prompt Doctor</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#888;'>The escalating prompt dojo — you write the prompts; an AI examiner decides when you've earned the next level.</p>", unsafe_allow_html=True)
    st.markdown("---")

    names = list(DOMAINS.keys())
    for i in range(0, len(names), 4):
        cols = st.columns(4)
        for j, col in enumerate(cols):
            idx = i + j
            if idx >= len(names):
                break
            name = names[idx]
            info = DOMAINS[name]
            with col:
                st.markdown(f"""
                <div style='border:1px solid #444;border-radius:12px;padding:20px;text-align:center;
                            margin:6px 0;background:#1a1a2e;'>
                    <div style='font-size:2.5rem;'>{info['emoji']}</div>
                    <div style='font-weight:bold;font-size:1rem;margin:6px 0;'>{name}</div>
                    <div style='font-size:0.8rem;color:#aaa;'>{info['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Select", key=f"sel_{name}", use_container_width=True):
                    st.session_state.update({
                        "domain": name, "page": "levels", "level": 1,
                        "passed": set(), "prompt": "", "verdict": None,
                        "output": "", "error": None, "rev_count": 0,
                    })
                    st.rerun()


# ---------- page 2: levels + examiner ----------
def page_levels():
    domain = st.session_state.domain
    info = DOMAINS[domain]

    col_h, col_back = st.columns([7, 1])
    with col_h:
        st.markdown(f"<h1>{info['emoji']} Prompt Doctor — {domain}</h1>", unsafe_allow_html=True)
    with col_back:
        st.markdown("<div style='padding-top:18px'>", unsafe_allow_html=True)
        if st.button("← Domains"):
            st.session_state.page = "domains"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # Level tracker
    st.markdown("---")
    cols = st.columns(5)
    for i, lvl in enumerate(LEVELS):
        n = lvl["level"]
        if n in st.session_state.passed:
            icon, color = "✅", "#00cc6633"
        elif n == st.session_state.level:
            icon, color = "▶️", "#ffaa0033"
        else:
            icon, color = "🔒", "#33333333"
        with cols[i]:
            st.markdown(
                f"<div style='text-align:center;padding:6px;border-radius:8px;background:{color};'>"
                f"<span style='font-size:1.3rem;'>{icon}</span><br>"
                f"<b style='font-size:0.82rem;'>L{n}: {lvl['name']}</b></div>",
                unsafe_allow_html=True,
            )
    st.markdown("---")

    left, right = st.columns([1, 1])

    # ---- LEFT PANEL ----
    with left:
        lvl = get_lvl(st.session_state.level)
        sample = get_sample_input(domain, st.session_state.level)

        st.markdown(f"### Level {lvl['level']}: {lvl['name']}")
        st.caption(lvl["description"])

        st.markdown("**📄 Sample Input**")
        st.info(sample)

        st.markdown("**🎯 Principles to satisfy**")
        for p in lvl["principles"]:
            st.markdown(f"- **{p['label']}**: {p['desc']}")

        st.divider()

        # Revision counter
        rev = st.session_state.rev_count
        st.markdown(f"**✍️ Your Prompt** &nbsp; <span style='color:#888;font-size:0.85rem;'>Revision #{rev}</span>", unsafe_allow_html=True)

        prompt = st.text_area(
            "prompt", value=st.session_state.prompt, height=220,
            placeholder="Write your prompt here — role, instruction, format, examples, constraints...",
            label_visibility="collapsed",
        )
        st.session_state.prompt = prompt

        # Temperature toggle (stretch goal)
        with st.expander("🌡️ Temperature Lab (stretch goal)"):
            st.caption("See how non-determinism affects your winning prompt.")
            temp = st.select_slider(
                "Temperature", options=[0.0, 0.3, 0.7, 1.0],
                value=st.session_state.temperature,
            )
            st.session_state.temperature = temp
            if temp == 0.0:
                st.caption("0.0 — fully deterministic")
            elif temp == 1.0:
                st.caption("1.0 — maximum randomness")

        c1, c2 = st.columns([3, 1])
        with c1:
            run = st.button("🚀 Run & Evaluate", type="primary", use_container_width=True,
                            disabled=not prompt.strip())
        with c2:
            if st.button("Clear", use_container_width=True):
                st.session_state.update({"prompt": "", "verdict": None, "output": "", "error": None})
                st.rerun()

        if run and prompt.strip():
            st.session_state.rev_count += 1
            _evaluate(lvl, prompt.strip(), sample)
            st.rerun()

    # ---- RIGHT PANEL ----
    with right:
        st.markdown("### 🔬 Examiner Verdict")

        if st.session_state.error:
            st.error(st.session_state.error)
            if "key" in st.session_state.error.lower() or "api" in st.session_state.error.lower():
                st.info("Get a free key at https://openrouter.ai/keys — add to `.env` as OPENROUTER_API_KEY=...")

        v = st.session_state.verdict
        if v:
            if v["verdict"] == "pass":
                st.success(f"✅ PASSED Level {v['level']}!  Revisions taken: {st.session_state.rev_count}")
            else:
                st.warning(f"🔄 Needs Revision — attempt #{st.session_state.rev_count}")

            st.divider()
            for p in v.get("principles", []):
                ok = p.get("pass", False)
                st.markdown(f"{'✅' if ok else '❌'} **{p.get('name', '')}**")
                if not ok:
                    if p.get("weakness"):
                        st.markdown(f"> 📝 _{p['weakness']}_")
                    if p.get("question"):
                        st.markdown(f"> 💡 {p['question']}")
                st.divider()

            st.markdown("**📤 Live Model Output**")
            st.text_area("out", value=st.session_state.output, height=160,
                         disabled=True, label_visibility="collapsed")

            with st.expander("Raw Examiner JSON"):
                st.json(v)

            if v["verdict"] == "pass":
                if st.session_state.level < 5:
                    if st.button("➡️ Advance to Next Level", type="primary", use_container_width=True):
                        st.session_state.update({
                            "level": st.session_state.level + 1,
                            "prompt": "", "verdict": None, "output": "",
                            "error": None, "rev_count": 0,
                        })
                        st.rerun()
                else:
                    st.balloons()
                    st.success("🏆 All 5 levels cleared! You've completed Prompt Doctor.")
        else:
            st.info("Write a prompt on the left, then click **Run & Evaluate**.")
            st.markdown("""
**The five-level ladder:**
| Lvl | Name | What to add |
|-----|------|-------------|
| 1 | Basic | Role + clear complete instruction |
| 2 | Structured | Explicit JSON output schema |
| 3 | Few-Shot | Worked examples for ambiguous cases |
| 4 | Reasoning | Chain-of-thought on a complex task |
| 5 | Robust | Defensive constraints against adversarial input |

**The one rule:** The examiner diagnoses — it never writes your fix.
""")


# ---------- evaluate ----------
def _evaluate(lvl, prompt, sample):
    st.session_state.update({"error": None, "verdict": None})

    r = run_prompt(prompt, sample, temperature=st.session_state.temperature)
    if not r["success"]:
        st.session_state.error = r["error"]
        return

    out = r["output"]
    st.session_state.output = out

    v = grade_prompt(lvl["level"], lvl["principles"], prompt, sample, out)
    st.session_state.verdict = v
    if v.get("error"):
        st.session_state.error = v["error"]

    if v["verdict"] == "pass":
        st.session_state.passed.add(lvl["level"])


# ---------- router ----------
if st.session_state.page == "domains":
    page_domains()
else:
    page_levels()
