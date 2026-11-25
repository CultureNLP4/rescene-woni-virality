"""발표용 그래프 생성: results/*.csv → results/visualization/*.png

실행 (저장소 최상위 폴더에서):
    python visualization/make_figures.py

필요 패키지: matplotlib
글꼴: 컴퓨터에 설치된 글꼴을 쓰지 않고 visualization/fonts/의 Noto Sans KR(SIL OFL 1.1)만 사용한다.
같은 이름의 글꼴이 시스템에 있어도 프로젝트 파일이 선택되도록 강제하고, 실행 시 검사한다.

먼저 분석 스크립트로 아래 CSV를 만들어 둔다.
    rescene_analysis.py h1 → h1_by_video.csv, h1_by_type.csv
    rescene_analysis.py h2 → h2_patterns.csv
    rescene_analysis.py h3 → h3_weekly_counts.csv, h3_before_after_20260502.csv
    rescene_analysis.py h4 → h4_mentions.csv
    sentiment_analysis.py summarize → sentiment_by_video.csv
    sentiment_analysis.py ad-summarize → h4_viewing_by_video.csv
"""
import csv
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates  # noqa: E402
import matplotlib.ticker  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT_DIR = HERE / "fonts"
RESULTS = ROOT / "results"
OUT = RESULTS / "visualization"

# ---------------------------------------------------------------- 색 (dataviz 기본 팔레트, 라이트 모드)
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
# 분류(A/B/C)는 모든 그래프에서 같은 색: 범주형 1~3번 슬롯(세 색은 모든 쌍 조합에서 색각 검증 통과)
CAT = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baf7a"}
CAT_NAME = {"A": "A 개인·예능", "B": "B 음악", "C": "C 외부·광고"}
# 감성: 양극(파랑↔빨강) + 회색 중간
SENT = {"긍정": "#2a78d6", "중립": "#d9d8d2", "혼합": "#a3a29a", "부정": "#e34948"}
# 확산 패턴: 순서가 있는 단계 → 파랑 한 가지의 밝기 단계(서수형)
PATTERN = {"개인만": "#86b6ef", "개인+그룹": "#3987e5", "개인+음악": "#1c5cab", "개인+그룹+음악": "#0d366b"}
# 광고 시청 표현: A/B/C 색과 겹치지 않는 범주형 슬롯(보라·분홍·노랑, validate_palette.js 통과).
# 분홍·노랑은 배경 대비가 3:1 미만이라 막대 끝에 합계 비율을 글자로 함께 표시한다.
VIEWING = {"의도적 시청만": "#6250d6", "둘 다": "#e87ba4", "반복 시청만": "#eda100"}


# ---------------------------------------------------------------- 글꼴

def use_project_font():
    regular, bold = FONT_DIR / "NotoSansKR-Regular.ttf", FONT_DIR / "NotoSansKR-Bold.ttf"
    for path in (regular, bold):
        if not path.exists():
            raise SystemExit(f"글꼴 파일이 없습니다: {path}")
    manager = font_manager.fontManager
    family = font_manager.FontProperties(fname=str(regular)).get_name()
    # 같은 이름의 시스템 글꼴을 목록에서 빼서, 이름으로 찾아도 프로젝트 파일만 선택되게 한다.
    manager.ttflist = [f for f in manager.ttflist if f.name != family]
    for path in (regular, bold):
        manager.addfont(str(path))
    plt.rcParams.update({
        "font.family": family,
        "axes.unicode_minus": False,
    })
    for weight, expected in (("normal", regular), ("bold", bold)):
        found = Path(font_manager.findfont(font_manager.FontProperties(family=family, weight=weight),
                                           fallback_to_default=False))
        if found.resolve() != expected.resolve():
            raise SystemExit(f"프로젝트 글꼴 대신 {found}가 선택되었습니다.")
    return family


def style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "figure.dpi": 100, "savefig.dpi": 200,
        "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelcolor": INK_2, "ytick.labelcolor": INK_2,
        "axes.edgecolor": BASELINE, "axes.linewidth": 1,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "grid.linestyle": "-",
        "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "font.size": 11, "axes.titlesize": 15, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.titlepad": 30,
        "legend.frameon": False, "legend.fontsize": 10,
        "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
    })


# ---------------------------------------------------------------- 공통

def read(name):
    path = RESULTS / name
    if not path.exists():
        raise SystemExit(f"{path}가 없습니다. 분석 스크립트를 먼저 실행하세요.")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ci(text):
    lo, hi = text.replace("–", "-").split("-")
    return float(lo), float(hi)


def finish(fig, ax, title, subtitle, note, filename):
    ax.set_title(title)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=10, color=INK_2, va="bottom")
    if note:
        # 범례·축 라벨 등 그림 안의 모든 요소보다 아래에 주석을 둔다
        fig.canvas.draw()
        bottom = fig.get_tightbbox(fig.canvas.get_renderer()).y0 / fig.get_figheight()
        fig.text(0.01, bottom - 0.015, note, fontsize=8.5, color=MUTED, ha="left", va="top")
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / filename, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print(f"  {OUT.relative_to(ROOT) / filename}")


def log_x(ax, ticks, lo, hi):
    ax.set_xscale("log")
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(lo, hi)


def dot_ci(ax, y, x, lo, hi, color):
    ax.plot([lo, hi], [y, y], color=color, lw=2, solid_capstyle="round", zorder=2)
    ax.scatter([x], [y], s=64, color=color, edgecolor=SURFACE, linewidth=2, zorder=3)


def category_legend(ax, keys="ABC", loc="lower right"):
    handles = [plt.Line2D([], [], marker="o", ls="", ms=8, color=CAT[k], mec=SURFACE, mew=2,
                          label=CAT_NAME[k]) for k in keys]
    ax.legend(handles=handles, loc=loc)


# ---------------------------------------------------------------- 그래프

def fig_weekly():
    """1. 주별 댓글 수: 원이 콘텐츠(A4·A5)와 바이럴 이전 MV(B2·B3·B5)"""
    rows = [r for r in read("h3_weekly_counts.csv") if r["주 시작(KST)"] >= "2026-01-01"]
    weeks = [date.fromisoformat(r["주 시작(KST)"]) for r in rows]
    # 패널별 색 조합은 validate_palette.js로 검증(인접 쌍 색각·일반 시각 기준 통과)
    panels = [("원이 콘텐츠", [("A4", "A4 갸루의 자세 (거제 야호 첫 등장)", CAT["A"]),
                             ("A5", "A5 거제 1편", "#e87ba4")]),
              ("바이럴 이전 공개 MV", [("B2", "B2 LOVE ATTACK", CAT["B"]),
                                  ("B3", "B3 Bloom", "#6250d6"),
                                  ("B5", "B5 YoYo", "#eda100")])]
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True, gridspec_kw={"hspace": 0.35})
    for ax, (label, series) in zip(axes, panels):
        for key, name, color in series:
            ax.plot(weeks, [int(r[key]) for r in rows], color=color, lw=2, label=name)
        ax.set_ylim(bottom=0)
        ax.set_ylabel("주별 댓글 수")
        ax.text(0, 1.03, label, transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
        for day, text, ha in ((date(2026, 5, 2), "5/2 기준일 ", "right"),
                              (date(2026, 5, 22), " 5/22 A5 공개", "left")):
            ax.axvline(day, color=MUTED, lw=1, zorder=1)
            if ax is axes[0]:
                ax.text(day, ax.get_ylim()[1] * 0.97, text, fontsize=9, color=INK_2, va="top", ha=ha)
        ax.legend(loc="upper right")
        ax.grid(axis="x", visible=False)
    axes[-1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%d"))
    fig.suptitle("주별 댓글 수", x=0.125, ha="left",
                 fontsize=15, fontweight="bold", y=0.98)
    finish(fig, axes[0], "",
           None, "주 시작일(월요일, KST) 기준, 2026년 1월 이후",
           "01_weekly_comments.png")


def fig_h1_by_video():
    """2. H1 영상별 신규 이용자 표현 비율"""
    rows = [r for r in read("h1_by_video.csv") if len(r["구분"]) == 2]
    fig, ax = plt.subplots(figsize=(9, 7))
    labels = []
    for i, r in enumerate(reversed(rows)):
        lo, hi = ci(r["95%CI"])
        dot_ci(ax, i, float(r["비율(%)"]), lo, hi, CAT[r["구분"][0]])
        labels.append(f"{r['구분']}  (n={int(r['전체']):,})")
    ax.set_yticks(range(len(rows)), labels)
    ax.set_xlim(left=0)
    ax.set_xlabel("신규 이용자 표현 댓글 비율 (%)")
    ax.grid(axis="y", visible=False)
    category_legend(ax)
    finish(fig, ax, "영상별 신규 이용자 표현 비율",
           "점: 비율, 선: 95% 신뢰구간",
           "신규 이용자 표현 7개 유형 중 하나 이상을 포함한 댓글의 비율",
           "02_h1_rate_by_video.png")


def fig_h1_by_type():
    """3. H1 유형별 A/B 비율비"""
    rows = read("h1_by_type.csv")
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for i, r in enumerate(reversed(rows)):
        lo, hi = ci(r["95%CI"])
        dot_ci(ax, i, float(r["비율비A/B"]), lo, hi, CAT["A"])
        ax.text(hi * 1.08, i, f"p(Holm) {r['p(Holm)']}", va="center", fontsize=9, color=INK_2)
    ax.set_yticks(range(len(rows)), [r["유형"] for r in reversed(rows)])
    log_x(ax, [0.1, 0.25, 0.5, 1, 2, 4], 0.1, 8)
    ax.axvline(1, color=BASELINE, lw=1.5, zorder=1)
    ax.set_xlabel("← B가 더 많음      비율비 A/B (로그 척도)      A가 더 많음 →")
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "신규 이용자 표현 유형별 비율비 (A/B)",
           "점: 비율비, 선: 95% 신뢰구간",
           "A 52,992건, B 49,886건", "03_h1_type_ratio.png")


def stacked_100(ax, labels, shares, colors, order):
    """가로 100% 누적 막대. 세그먼트 사이 2px 간격, 넓은 칸에만 비율 표기"""
    for i, row in enumerate(shares):
        left = 0
        for name in order:
            width = row[name]
            if width <= 0:
                continue
            ax.barh(i, width, left=left, height=0.56, color=colors[name],
                    edgecolor=SURFACE, linewidth=2)
            if width >= 7:
                dark = colors[name] in ("#d9d8d2", "#86b6ef", "#a3a29a")
                ax.text(left + 1, i, f"{width:.0f}%", va="center", fontsize=9,
                        color=INK if dark else "#ffffff")
            left += width
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=colors[n], label=n) for n in order],
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=len(order))


def fig_h2_patterns():
    """4. H2 원이 언급 댓글의 확산 패턴"""
    rows = {r["구분"][0]: r for r in read("h2_patterns.csv") if "전체" in r["구분"]}
    keys = ["C", "B", "A"]
    shares = []
    for k in keys:
        n = int(rows[k]["원이언급"])
        shares.append({p: 100 * int(rows[k][p]) / n for p in PATTERN})
    labels = [f"{CAT_NAME[k]}  (원이 언급 {int(rows[k]['원이언급']):,}건)" for k in keys]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    stacked_100(ax, labels, shares, PATTERN, list(PATTERN))
    finish(fig, ax, "원이 언급 댓글의 관심 확장 패턴",
           "원이 언급 댓글 = 100%",
           None, "04_h2_patterns.png")


def fig_h3_before_after():
    """5. H3 바이럴 전후 변화 (B2+B3+B5, 기준일 2026-05-02)"""
    rows = [r for r in read("h3_before_after_20260502.csv") if r["영상"] == "B2+B3+B5"]
    fig, ax = plt.subplots(figsize=(10, 6))
    for i, r in enumerate(reversed(rows)):
        rr = float(r["비율비 이후/이전"])
        lo, hi = ci(r["95%CI"])
        significant = r["p(Holm)"] in ("<0.001",) or float(r["p(Holm)"].lstrip("<")) < 0.05
        color = CAT["B"] if significant else MUTED
        dot_ci(ax, i, rr, lo, hi, color)
        ax.text(9.5, i, f"{r['이전(%)']}% → {r['이후(%)']}%", va="center", ha="right",
                fontsize=9.5, color=INK_2)
    ax.set_yticks(range(len(rows)), [r["지표"] for r in reversed(rows)])
    log_x(ax, [0.25, 0.5, 1, 2, 4], 0.2, 10)
    ax.axvline(1, color=BASELINE, lw=1.5, zorder=1)
    ax.set_xlabel("← 이후 감소      비율비 이후/이전 (로그 척도)      이후 증가 →")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[
        plt.Line2D([], [], marker="o", ls="", ms=8, color=CAT["B"], mec=SURFACE, mew=2,
                   label="유의함 (Holm 보정 p<0.05)"),
        plt.Line2D([], [], marker="o", ls="", ms=8, color=MUTED, mec=SURFACE, mew=2, label="유의하지 않음")],
        loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    before = int(rows[0]["이전 n"])
    after = int(rows[0]["이후 n"])
    finish(fig, ax, "바이럴 기준일 전후 지표 변화 (B2·B3·B5)",
           "기준일 2026-05-02 (KST), 오른쪽 숫자: 이전 → 이후 비율",
           f"이전 {before:,}건, 이후 {after:,}건(감성은 분류된 댓글 기준), 전체 기간 비교", "05_h3_before_after.png")


def fig_h4_woni():
    """6. H4 영상별 원이 언급 비율"""
    rows = read("h4_mentions.csv")
    fig, ax = plt.subplots(figsize=(9, 7))
    for i, r in enumerate(reversed(rows)):
        lo, hi = ci(r["원이95%CI"])
        dot_ci(ax, i, float(r["원이(%)"]), lo, hi, CAT[r["영상"][0]])
    ax.set_yticks(range(len(rows)), [f"{r['영상']}  (n={int(r['분석대상']):,})" for r in reversed(rows)])
    ax.set_xlim(left=0)
    ax.set_xlabel("원이를 언급한 댓글 비율 (%)")
    ax.grid(axis="y", visible=False)
    category_legend(ax)
    finish(fig, ax, "영상별 원이 언급 비율",
           "점: 비율, 선: 95% 신뢰구간",
           "C는 이벤트 응모 댓글 제외", "06_h4_woni_mentions.png")


def fig_sentiment():
    """7. 영상별 감성 분포"""
    rows = [r for r in read("sentiment_by_video.csv") if len(r["구분"]) == 2]
    rows = list(reversed(rows))
    order = ["긍정", "중립", "혼합", "부정"]
    shares = [{s: float(r[f"{s}(%)"]) for s in order} for r in rows]
    labels = [f"{r['구분']}  (n={int(r['정상']):,})" for r in rows]
    fig, ax = plt.subplots(figsize=(10, 7.5))
    stacked_100(ax, labels, shares, SENT, order)
    # 분류 구분선
    for boundary in (4.5, 9.5):
        ax.axhline(boundary, color=BASELINE, lw=1)
    finish(fig, ax, "영상별 댓글 감성 분포",
           "B2·B3·B5는 전체 댓글, 나머지 영상은 300건 무작위 표본",
           "gpt-6.2-sol zero-shot 분류",
           "07_sentiment_by_video.png")


def fig_ad_viewing():
    """8. 광고 영상별 의도적·반복 시청 표현 비율 (이벤트 참여 댓글 제외)"""
    names = {"C1": "C1 나랑드사이다", "C2": "C2 우리은행", "C3": "C3 CU", "C4": "C4 카사베르디",
             "C5": "C5 메가패스", "C 전체": "C 전체"}
    rows = list(reversed(read("h4_viewing_by_video.csv")))  # 위에서부터 C1 … C5, 맨 아래 C 전체
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for i, r in enumerate(rows):
        n = int(r["이벤트 제외 후"])
        both = int(r["의도적 시청"]) + int(r["반복 시청"]) - int(r["둘 중 하나"])
        parts = {"의도적 시청만": int(r["의도적 시청"]) - both, "둘 다": both,
                 "반복 시청만": int(r["반복 시청"]) - both}
        left = 0.0
        for name, count in parts.items():
            width = 100 * count / n
            ax.barh(i, width, left=left, height=0.56, color=VIEWING[name], edgecolor=SURFACE, linewidth=2)
            left += width
        lo, hi = ci(r["95%CI"])
        ax.errorbar(left, i, xerr=[[left - lo], [hi - left]], fmt="none", ecolor=INK, elinewidth=1.5,
                    capsize=5, capthick=1.5, zorder=3)
        ax.text(hi + 0.2, i, f"{r['비율(%)']}%", va="center", fontsize=10, color=INK)
    ax.set_yticks(range(len(rows)), [f"{names[r['영상']]}  (n={int(r['이벤트 제외 후']):,})" for r in rows])
    ax.axhline(0.5, color=BASELINE, lw=1)
    ax.set_xlim(0, 12)
    ax.set_xlabel("댓글 비율 (%)")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=n) for n, c in VIEWING.items()],
              loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)
    finish(fig, ax, "광고 영상별 의도적·반복 시청 표현 비율",
           "막대: 유형별 구성, 막대 끝 선: 합계의 95% 신뢰구간",
           "이벤트 참여 댓글 제외, gpt-6.2-sol zero-shot 분류",
           "08_h4_ad_viewing.png")


def main():
    family = use_project_font()
    style()
    print(f"글꼴: {family} ({FONT_DIR.relative_to(ROOT)})")
    print("그래프 저장:")
    for make in (fig_weekly, fig_h1_by_video, fig_h1_by_type, fig_h2_patterns,
                 fig_h3_before_after, fig_h4_woni, fig_sentiment, fig_ad_viewing):
        make()


if __name__ == "__main__":
    main()
