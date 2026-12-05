import json
import os

import streamlit as st

SAVE_FILE = "trpg_data.json"   # None 으로 바꾸면 파일 저장 안 함 (새로고침 시 초기화)

st.set_page_config(page_title="TRPG 상태창", layout="wide")
ss = st.session_state

# ---------- 항목 정의 ----------
# key: (라벨, 정수 여부)
FIELDS = {
    "strength": ("💪 힘", False), "toughness": ("🛡️ 맷집", False),
    "speed": ("🏃 속도", False), "intelligence": ("🧠 지능", False),
    "HP": ("❤️ HP", True), "current_energy": ("⚡ 에너지", True),
    "stress": ("😖 스트레스", True), "temp": ("🌡️ 체온", False),
    "speech": ("🗣️ 화술", True), "weapon": ("🗡️ 무기 공격력", False),
}
STATS = ["strength", "toughness", "speed", "intelligence"]      # 랭크(ABC)도 같이 표시
LISTS = {"talent": "✨ 재능", "status": "🩹 상태", "inventory": "🎒 인벤토리"}

RANKS = [(40, "Non_measurable"), (36, "X+"), (32, "X"), (28, "X-"), (25, "L+"), (22, "L"),
         (19, "L-"), (16, "SS+"), (14, "SS"), (12, "SS-"), (10, "S+"), (8, "S"), (6, "S-"),
         (5, "A+"), (4, "A"), (3, "A-"), (2.5, "B+"), (2, "B"), (1.5, "B-"), (1.2, "C+"),
         (1, "C"), (0.8, "C-"), (0.5, "D+"), (0.3, "D"), (0.1, "D-"), (0, "F")]


def get_rank(v):
    for th, r in RANKS:
        if v >= th:
            return r
    return "Error"


# ---------- 게임 로직 (옛 코드 기반) ----------
def new_player(talent=None):
    return {"strength": 1, "toughness": 1, "speed": 1, "intelligence": 1,
            "HP": 120, "current_energy": 60, "stress": 0, "temp": 36.5, "speech": 0,
            "weapon": 0, "talent": [talent] if talent else [], "status": [], "inventory": []}


def auto_status(p):
    """체온으로 자동 결정되는 상태 (수동 상태 리스트와 별개)"""
    t = p["temp"]
    if t >= 42 or t <= 32:
        return ["dead"]
    if t >= 38:
        return ["미열"]
    if t <= 35:
        return ["오한"]
    return []


def get_stat(p, stat):
    v = p[stat]
    for s in p["status"] + auto_status(p):
        if s == "stun" and stat == "speed":
            return 0
        if s == "slow" and stat == "speed":
            v *= 0.5
        if s == "미열" and stat == "strength":
            v -= 2
        if s == "오한" and stat == "speed":
            v -= 2
    return max(0.1, v)


def derived(p):
    tough = get_stat(p, "toughness")
    return {"max_HP": int(round(100 + tough * 20)),
            "max_energy": int(50 + tough * 10),
            "ATK": round(2 + get_stat(p, "strength") + p["weapon"], 2)}


def commit():
    """최대치 초과 보정 + 저장"""
    for p in ss.players.values():
        d = derived(p)
        p["HP"] = min(p["HP"], d["max_HP"])
        p["current_energy"] = min(p["current_energy"], d["max_energy"])
    if SAVE_FILE:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(ss.players, f, ensure_ascii=False, indent=2)


def notify(msg):
    """print 대신 쓰는 정보바 메시지"""
    ss.msg = msg
    ss.history.insert(0, msg)
    del ss.history[50:]


# ---------- 초기화 ----------
if "players" not in ss:
    ss.players = {}
    if SAVE_FILE and os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, encoding="utf-8") as f:
            ss.players = json.load(f)
        for p in ss.players.values():                      # 빠진 항목은 기본값으로 채움
            for k, v in new_player().items():
                p.setdefault(k, v)
    if not ss.players:
        ss.players = {"플레이어1": new_player()}
    ss.msg, ss.history = "", []
    commit()


# ---------- 콜백 ----------
def add_player():
    name = ss.new_name.strip()
    if name and name not in ss.players:
        ss.players[name] = new_player(ss.new_talent.strip() or None)
        commit()
        notify(f"{name} 추가됨")
    ss.new_name = ss.new_talent = ""


def del_player(p):
    ss.players.pop(p, None)
    commit()
    notify(f"{p} 삭제됨")


def change(p, key, mode):
    """mode: +1 증가, -1 감소, 0 입력값으로 직접 설정"""
    amount = ss[f"num_{p}_{key}"]
    pl = ss.players[p]
    old = pl[key]
    new = amount if mode == 0 else old + mode * amount
    pl[key] = int(new) if FIELDS[key][1] else round(new, 2)
    commit()
    notify(f"{p}: {FIELDS[key][0]} {old:g} → {pl[key]:g}")


def add_item(p, f):
    text = ss[f"txt_{p}_{f}"].strip()
    if text:
        ss.players[p][f].append(text)
        commit()
        notify(f"{p}: {LISTS[f]}에 '{text}' 추가")
    ss[f"txt_{p}_{f}"] = ""


def del_item(p, f):
    idx = ss[f"idx_{p}_{f}"]
    items = ss.players[p][f]
    if 0 <= idx < len(items):
        removed = items.pop(idx)
        commit()
        notify(f"{p}: {LISTS[f]}에서 {idx}번 '{removed}' 삭제")
    else:
        notify(f"{p}: {LISTS[f]}에 {idx}번 항목이 없어요")


# ---------- 화면 ----------
with st.sidebar:
    st.header("플레이어 추가")
    st.text_input("이름", key="new_name")
    st.text_input("재능 (선택)", key="new_talent")
    st.button("추가", on_click=add_player)

st.title("🎲 TRPG 상태창")

# 정보바 (옛 코드의 print 역할)
if ss.msg:
    st.info(ss.msg)
with st.expander("📜 변경 기록"):
    for line in ss.history:
        st.text(line)

if not ss.players:
    st.info("왼쪽에서 플레이어를 추가하세요.")
    st.stop()

tabs = st.tabs(list(ss.players))
for tab, (p, pl) in zip(tabs, list(ss.players.items())):
    with tab:
        d = derived(pl)
        all_status = pl["status"] + auto_status(pl)

        # 경고 배너
        if "dead" in all_status or pl["HP"] <= 0 or pl["stress"] >= 100:
            st.error(f"💀 {p} 사망 조건 충족 (HP {pl['HP']}, 스트레스 {pl['stress']}, 상태 {all_status})")
        if pl["current_energy"] <= 0:
            st.warning("😵 에너지 0 — 기절")
        if "stun" in all_status:
            st.warning("💫 stun 상태 — 속도 0")

        left, right = st.columns(2)

        with left:
            st.subheader("📊 능력치")
            m = st.columns(3)
            m[0].metric("⚔️ ATK", f"{d['ATK']:g}")
            m[1].metric("최대 HP", d["max_HP"])
            m[2].metric("최대 에너지", d["max_energy"])
            st.caption("ATK·최대치는 힘/맷집/무기에서 자동 계산돼요. 값 입력 후 ＋ ／ － ／ = (직접 설정)")

            for key, (label, is_int) in FIELDS.items():
                c = st.columns([3, 2, 1, 1, 1])
                with c[0]:
                    if key in STATS:
                        eff = get_stat(pl, key)
                        diff = round(eff - pl[key], 2)
                        st.metric(label, f"{eff:g}  [{get_rank(eff)}]",
                                  delta=f"{diff:+g} (상태이상)" if diff else None)
                    elif key == "HP":
                        st.metric(label, f"{pl['HP']}/{d['max_HP']}")
                        st.progress(max(0.0, min(1.0, pl["HP"] / d["max_HP"])))
                    elif key == "current_energy":
                        st.metric(label, f"{pl[key]}/{d['max_energy']}")
                        st.progress(max(0.0, min(1.0, pl[key] / d["max_energy"])))
                    elif key == "stress":
                        st.metric(label, f"{pl[key]}/100")
                        st.progress(max(0.0, min(1.0, pl[key] / 100)))
                    elif key == "temp":
                        st.metric(label, f"{pl[key]:.1f}°C")
                    else:
                        st.metric(label, f"{pl[key]:g}")
                if is_int:
                    c[1].number_input("값", value=1, step=1, key=f"num_{p}_{key}",
                                      label_visibility="collapsed")
                else:
                    c[1].number_input("값", value=1.0, step=0.1, format="%g", key=f"num_{p}_{key}",
                                      label_visibility="collapsed")
                c[2].button("＋", key=f"inc_{p}_{key}", on_click=change, args=(p, key, 1))
                c[3].button("－", key=f"dec_{p}_{key}", on_click=change, args=(p, key, -1))
                c[4].button("=", key=f"set_{p}_{key}", on_click=change, args=(p, key, 0))

            st.button("🗑 이 플레이어 삭제", key=f"delp_{p}", on_click=del_player, args=(p,))

        with right:
            for f, title in LISTS.items():
                st.subheader(title)
                if pl[f]:
                    for i, it in enumerate(pl[f]):
                        st.write(it)
                else:
                    st.caption("(비어 있음)")
                if f == "status":
                    auto = auto_status(pl)
                    st.caption("인식 키워드: dead, stun, slow, 미열, 오한"
                               + (f"  |  체온 자동 상태: {', '.join(auto)}" if auto else ""))
                a = st.columns([4, 1])
                a[0].text_input("추가", key=f"txt_{p}_{f}", label_visibility="collapsed",
                                placeholder="추가할 내용")
                a[1].button("추가", key=f"add_{p}_{f}", on_click=add_item, args=(p, f))
                r = st.columns([4, 1])
                r[0].number_input("삭제할 번호", min_value=0, step=1, key=f"idx_{p}_{f}",
                                  label_visibility="collapsed")
                r[1].button("삭제", key=f"del_{p}_{f}", on_click=del_item, args=(p, f))
                st.divider()

# ============ 친밀도 시스템 ============
# 데이터: pl["affinity"] = {"대상": "친밀도 문자열", ...}
# 같은 대상을 다시 입력하면 값이 '덮어써짐' (수정), 없는 대상이면 새로 추가됨.
# 기존 코드의 new_player()에 "affinity": {} 를 넣으면 깔끔하지만,
# 안 넣어도 아래 setdefault 때문에 기존 저장 데이터와 호환돼요.


def set_affinity(p):
    t = ss[f"aff_t_{p}"].strip()
    v = ss[f"aff_v_{p}"].strip()
    if not t or not v:
        notify("대상과 친밀도를 모두 입력하세요")
        return
    aff = ss.players[p].setdefault("affinity", {})
    old = aff.get(t)
    aff[t] = v
    commit()
    if old is None:
        notify(f"{p}: {t} 친밀도 '{v}' 추가")
    else:
        notify(f"{p}: {t} 친밀도 '{old}' → '{v}'")
    ss[f"aff_t_{p}"] = ss[f"aff_v_{p}"] = ""


def del_affinity(p):
    t = ss[f"aff_t_{p}"].strip()
    aff = ss.players[p].setdefault("affinity", {})
    if t in aff:
        old = aff.pop(t)
        commit()
        notify(f"{p}: {t} 친밀도 '{old}' 삭제")
    else:
        notify(f"{p}: '{t}' 대상이 없어요")
    ss[f"aff_t_{p}"] = ss[f"aff_v_{p}"] = ""


def render_affinity(p, pl):
    """탭 안(for tab 루프 내부)에서 render_affinity(p, pl) 호출"""
    st.subheader("💞 친밀도")
    aff = pl.setdefault("affinity", {})
    if aff:
        for t, v in aff.items():
            st.write(f"**{t}** — {v}")
    else:
        st.caption("(비어 있음)")
    c = st.columns([2, 2, 1, 1])
    c[0].text_input("대상", key=f"aff_t_{p}", label_visibility="collapsed", placeholder="대상")
    c[1].text_input("친밀도", key=f"aff_v_{p}", label_visibility="collapsed", placeholder="친밀도")
    c[2].button("설정", key=f"aff_set_{p}", on_click=set_affinity, args=(p,))
    c[3].button("삭제", key=f"aff_del_{p}", on_click=del_affinity, args=(p,))

 render_affinity(p, pl)   #

# ================= 상호작용 (기존 코드 맨 뒤에 그대로 붙여넣기) =================
import random


def hit_chance(a, d, bonus=0):
    """명중률: 70 + (공격자 속도 - 방어자 속도) * 5 + 보정, 5~95%"""
    c = 70 + (get_stat(a, "speed") - get_stat(d, "speed")) * 5 + bonus
    return max(5, min(95, c))


def flee_chance(runner, chaser, bonus=0):
    """도망 확률: 50 + (도망자 속도 - 추격자 속도) * 10 + 보정, 0~100%"""
    c = 50 + (get_stat(runner, "speed") - get_stat(chaser, "speed")) * 10 + bonus
    return max(0, min(100, c))


def report(msg):
    notify(msg)      # 정보바 + 변경 기록
    st.toast(msg)    # 화면 아래쪽에서도 바로 보이게


def do_attack():
    an, dn, bonus = ss.atk_a, ss.atk_d, ss.atk_b
    if an == dn or an not in ss.players or dn not in ss.players:
        report("공격자와 대상을 서로 다르게 골라주세요")
        return
    a, d = ss.players[an], ss.players[dn]
    chance = hit_chance(a, d, bonus)
    dice = random.randint(1, 100)
    if dice <= chance:
        dmg = int(round(derived(a)["ATK"]))
        d["HP"] -= dmg
        commit()
        msg = (f"⚔️ {an}→{dn} 명중! (명중률 {chance:g}%, 주사위 {dice}) "
               f"{dmg} 데미지 → HP {d['HP']}/{derived(d)['max_HP']}")
        if d["HP"] <= 0:
            msg += " 💀 사망"
    else:
        msg = f"⚔️ {an}→{dn} 빗나감.. (명중률 {chance:g}%, 주사위 {dice})"
    report(msg)


def do_flee():
    rn, cn, bonus = ss.fl_r, ss.fl_c, ss.fl_b
    if rn == cn or rn not in ss.players or cn not in ss.players:
        report("도망자와 추격자를 서로 다르게 골라주세요")
        return
    chance = flee_chance(ss.players[rn], ss.players[cn], bonus)
    dice = random.randint(1, 100)
    if dice <= chance:
        report(f"🏃 {rn}이(가) {cn}에게서 도망쳤다! (확률 {chance:g}%, 주사위 {dice})")
    else:
        report(f"🏃 {rn}이(가) {cn}에게서 도망칠 수 없었다.. (확률 {chance:g}%, 주사위 {dice})")


st.divider()
st.header("⚔️ 상호작용")
_names = list(ss.players)
col_a, col_f = st.columns(2)

with col_a:
    st.subheader("공격")
    st.selectbox("공격자", _names, key="atk_a")
    st.selectbox("대상", _names, index=min(1, len(_names) - 1), key="atk_d")
    st.number_input("명중 보정(±%)", value=0, step=5, key="atk_b")
    if ss.atk_a != ss.atk_d:
        _a, _d = ss.players[ss.atk_a], ss.players[ss.atk_d]
        st.caption(f"예상 명중률 {hit_chance(_a, _d, ss.atk_b):g}%  |  데미지 {int(round(derived(_a)['ATK']))}")
    st.button("공격!", on_click=do_attack, type="primary")

with col_f:
    st.subheader("도망")
    st.selectbox("도망자", _names, key="fl_r")
    st.selectbox("추격자", _names, index=min(1, len(_names) - 1), key="fl_c")
    st.number_input("도망 보정(±%)", value=0, step=5, key="fl_b")
    if ss.fl_r != ss.fl_c:
        st.caption(f"예상 도망 확률 {flee_chance(ss.players[ss.fl_r], ss.players[ss.fl_c], ss.fl_b):g}%")
    st.button("도망!", on_click=do_flee, type="primary")
