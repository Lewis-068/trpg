import json
import random

import pandas as pd
import streamlit as st

st.set_page_config(page_title="TRPG GM 패널", layout="wide")

STAT_COLS = ["name", "team", "hp", "max_hp", "mp", "atk", "defense", "spd", "note"]
SKILL_TYPES = {"attack": "공격", "pierce": "관통(방어 50% 무시)", "heal": "회복"}


def default_skills():
    return {"기본공격": {"mult": 1.0, "mp": 0, "type": "attack"}}


def sample_chars():
    return [
        {"name": "아렌", "team": "PC", "hp": 40, "max_hp": 40, "mp": 5, "atk": 9, "defense": 6, "spd": 4, "note": "기사",
         "skills": {**default_skills(), "방패 강타": {"mult": 1.5, "mp": 2, "type": "attack"}}},
        {"name": "리아", "team": "PC", "hp": 26, "max_hp": 26, "mp": 14, "atk": 11, "defense": 2, "spd": 5, "note": "마법사",
         "skills": {**default_skills(), "불꽃 화살": {"mult": 1.8, "mp": 3, "type": "pierce"},
                    "응급 치유": {"mult": 1.2, "mp": 4, "type": "heal"}}},
        {"name": "카이", "team": "PC", "hp": 30, "max_hp": 30, "mp": 6, "atk": 10, "defense": 3, "spd": 8, "note": "도적",
         "skills": {**default_skills(), "급소 찌르기": {"mult": 2.0, "mp": 3, "type": "pierce"}}},
        {"name": "먼지 골렘", "team": "적", "hp": 60, "max_hp": 60, "mp": 0, "atk": 10, "defense": 7, "spd": 2, "note": "보스",
         "skills": {**default_skills(), "책장 내려치기": {"mult": 1.6, "mp": 0, "type": "attack"}}},
    ]


ss = st.session_state
ss.setdefault("chars", sample_chars())
ss.setdefault("log", [])
ss.setdefault("round", 1)


def find(name):
    return next(c for c in ss.chars if c["name"] == name)


def log(msg):
    ss.log.insert(0, f"[R{ss.round}] {msg}")


# ---------- 사이드바: 저장/불러오기, 캐릭터 추가 ----------
with st.sidebar:
    st.header("세션")
    st.download_button("💾 저장(JSON)", json.dumps({"chars": ss.chars, "log": ss.log, "round": ss.round},
                                                 ensure_ascii=False, indent=2),
                       file_name="trpg_session.json")
    up = st.file_uploader("불러오기", type="json")
    if up and st.button("불러오기 적용"):
        d = json.load(up)
        ss.chars, ss.log, ss.round = d["chars"], d["log"], d["round"]
        st.rerun()

    st.header("캐릭터 추가")
    with st.form("add_char", clear_on_submit=True):
        n = st.text_input("이름")
        t = st.selectbox("진영", ["PC", "적", "NPC"])
        hp = st.number_input("HP", 1, 999, 30)
        mp = st.number_input("MP", 0, 999, 5)
        atk = st.number_input("공격력", 0, 99, 8)
        df_ = st.number_input("방어력", 0, 99, 3)
        spd = st.number_input("속도", 0, 99, 5)
        if st.form_submit_button("추가") and n and n not in [c["name"] for c in ss.chars]:
            ss.chars.append({"name": n, "team": t, "hp": hp, "max_hp": hp, "mp": mp, "atk": atk,
                             "defense": df_, "spd": spd, "note": "", "skills": default_skills()})
            st.rerun()

st.title("🎲 TRPG GM 패널")

# ---------- 스탯 표 (직접 수정 가능) ----------
c1, c2 = st.columns([3, 1])
c1.subheader("캐릭터 현황 (표를 직접 수정/행 삭제 가능)")
c2.metric("라운드", ss.round)
if c2.button("다음 라운드 ▶"):
    ss.round += 1
    st.rerun()

df = pd.DataFrame([{k: c[k] for k in STAT_COLS} for c in ss.chars], columns=STAT_COLS)
edited = st.data_editor(df, num_rows="dynamic", use_container_width=True, key="editor")
old = {c["name"]: c for c in ss.chars}
new = []
for r in edited.to_dict("records"):
    if not r.get("name") or pd.isna(r["name"]):
        continue
    base = old.get(r["name"], {"skills": default_skills()})
    for k in ["hp", "max_hp", "mp", "atk", "defense", "spd"]:
        r[k] = 0 if pd.isna(r[k]) else int(r[k])
    r["team"] = "PC" if pd.isna(r["team"]) else r["team"]
    r["note"] = "" if pd.isna(r["note"]) else r["note"]
    new.append({**base, **r})
ss.chars = new

if not ss.chars:
    st.stop()

names = [c["name"] for c in ss.chars]
order = sorted(ss.chars, key=lambda c: -c["spd"])
st.caption("행동 순서(속도순): " + " → ".join(f'{c["name"]}' for c in order if c["hp"] > 0))

# ---------- 전투 처리 ----------
st.subheader("⚔️ 행동 처리")
a_col, s_col, t_col = st.columns(3)
actor_name = a_col.selectbox("행동자", names)
actor = find(actor_name)
skill_name = s_col.selectbox("스킬", list(actor["skills"].keys()))
target_name = t_col.selectbox("대상", names, index=min(1, len(names) - 1))

o1, o2, o3 = st.columns(3)
use_dice = o1.checkbox("d6 주사위 보너스", value=True)
bonus = o2.number_input("수동 보정(±)", -50, 50, 0)
o3.write("")

if st.button("실행", type="primary"):
    target = find(target_name)
    sk = actor["skills"][skill_name]
    if actor["mp"] < sk["mp"]:
        st.error(f'{actor_name}의 MP 부족 (필요 {sk["mp"]}, 보유 {actor["mp"]})')
    else:
        actor["mp"] -= sk["mp"]
        roll = random.randint(1, 6) if use_dice else 0
        power = actor["atk"] * sk["mult"]
        if sk["type"] == "heal":
            amt = max(1, round(power + roll + bonus))
            target["hp"] = min(target["max_hp"], target["hp"] + amt)
            log(f'{actor_name}의 [{skill_name}] → {target_name} HP +{amt} (주사위 {roll}) → {target["hp"]}/{target["max_hp"]}')
        else:
            d = target["defense"] * (0.5 if sk["type"] == "pierce" else 1)
            dmg = max(1, round(power - d + roll + bonus))
            target["hp"] = max(0, target["hp"] - dmg)
            msg = (f'{actor_name}의 [{skill_name}] → {target_name} HP -{dmg} '
                   f'(공격 {power:.0f} - 방어 {d:.1f} + 주사위 {roll} + 보정 {bonus}) → {target["hp"]}/{target["max_hp"]}')
            if target["hp"] == 0:
                msg += " 💀 전투불능"
            log(msg)
        st.rerun()

# ---------- 스킬 편집 ----------
with st.expander("스킬 관리"):
    who = st.selectbox("캐릭터", names, key="skill_who")
    ch = find(who)
    st.json(ch["skills"])
    with st.form("add_skill", clear_on_submit=True):
        sn = st.text_input("스킬 이름")
        sm = st.number_input("배율", 0.1, 10.0, 1.5, 0.1)
        sc = st.number_input("MP 소모", 0, 99, 2)
        stp = st.selectbox("유형", list(SKILL_TYPES), format_func=SKILL_TYPES.get)
        if st.form_submit_button("추가/덮어쓰기") and sn:
            ch["skills"][sn] = {"mult": sm, "mp": sc, "type": stp}
            st.rerun()
    rm = st.selectbox("삭제할 스킬", [""] + list(ch["skills"].keys()))
    if rm and st.button("스킬 삭제"):
        del ch["skills"][rm]
        st.rerun()

# ---------- 로그 ----------
st.subheader("📜 전투 로그")
if st.button("로그 비우기"):
    ss.log = []
    st.rerun()
for line in ss.log[:30]:
    st.text(line)
