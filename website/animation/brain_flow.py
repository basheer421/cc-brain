"""cc-brain in one story: you tell one agent something on Monday, another agent remembers it on Tuesday.

Nothing disappears: earlier steps dim but stay readable, so a viewer who looks away loses nothing.
Render (from this dir):  ./render.sh   -> out/brain-flow.{mp4,gif}
"""

from manim import (DOWN, LEFT, RIGHT, UP, UL, AddTextLetterByLetter, AnimationGroup, Circle, FadeIn,
                   Indicate, LaggedStart, RoundedRectangle, Line, Scene, Text, Transform, VGroup, config, smooth)

config.background_color = "#000000"
config.pixel_width, config.pixel_height, config.frame_rate = 1920, 1080, 30

FONT = "Inter"
FG, DIM, MUTED, BORDER, PANEL = "#f2f4f5", "#8b949e", "#57606a", "#30363d", "#0d1117"
PI, CLAUDE, BRAIN = "#58a6ff", "#d97757", "#a5b4c8"
SIZE = 25


def t(s, color=FG, size=SIZE, weight="NORMAL"):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight)


def window(title, day, accent, center):
    box = RoundedRectangle(corner_radius=0.18, width=6.7, height=4.5, stroke_color=BORDER, stroke_width=2,
                           fill_color=PANEL, fill_opacity=1).move_to(center)
    bar_y = box.get_top()[1] - 0.32
    dots = VGroup(*[Circle(radius=0.07, stroke_width=0, fill_color=c, fill_opacity=1)
                    for c in ("#ff5f57", "#febc2e", "#28c840")]).arrange(RIGHT, buff=0.12)
    dots.move_to([box.get_left()[0] + 0.45, bar_y, 0])
    name = t(title, accent, 24, "BOLD").next_to(dots, RIGHT, buff=0.3)
    when = t(day, DIM, 22).move_to([box.get_right()[0] - 0.25, bar_y, 0], aligned_edge=RIGHT)
    sep = Line(box.get_left() + UP * 0, box.get_right(), stroke_color=BORDER, stroke_width=1)
    sep.move_to([box.get_center()[0], bar_y - 0.32, 0])
    return VGroup(box, dots, name, when, sep)


class Chat:
    """Lines stacked top-down inside a window."""

    def __init__(self, win):
        self.x = win[0].get_left()[0] + 0.35
        self.y = win[4].get_center()[1] - 0.3

    def place(self, mob, gap=0.16):
        mob.move_to([self.x, self.y, 0], aligned_edge=UL)
        self.y = mob.get_bottom()[1] - gap
        return mob


def msg(who, color, lines):
    head = t(who, color, SIZE, "BOLD")
    body = VGroup(*[t(l) for l in lines]).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
    return VGroup(head, body).arrange(DOWN, buff=0.08, aligned_edge=LEFT)


def fact(kind, text):
    k, v = t(kind, BRAIN, 22, "BOLD"), t(text, FG, 24)
    row = VGroup(k, v).arrange(RIGHT, buff=0.22)
    box = RoundedRectangle(corner_radius=0.14, width=row.width + 0.5, height=0.62, stroke_color=BRAIN,
                           stroke_width=1.5, fill_color=BRAIN, fill_opacity=0.08)
    return VGroup(box, row.move_to(box))


class BrainFlow(Scene):
    def construct(self):
        tag = t("Learn once. Recall anywhere.", FG, 34, "BOLD").move_to(UP * 3.55)

        # memory bar along the bottom
        mem_box = RoundedRectangle(corner_radius=0.18, width=13.6, height=1.55, stroke_color=BRAIN,
                                   stroke_width=2, fill_color=BRAIN, fill_opacity=0.05).move_to(DOWN * 2.95)
        mem_title = t("cc-brain memory", BRAIN, 22, "BOLD").move_to(
            mem_box.get_corner(UL) + RIGHT * 0.3 + DOWN * 0.28, aligned_edge=UL)
        mem_empty = t("empty", MUTED, 22).move_to(mem_box.get_center() + DOWN * 0.15)
        memory = VGroup(mem_box, mem_title)

        # Monday: Pi
        pi_win = window("Pi", "Monday", PI, LEFT * 3.45 + UP * 0.75)
        pi_chat = Chat(pi_win)
        self.play(FadeIn(pi_win, shift=UP * 0.2), FadeIn(memory), FadeIn(mem_empty), run_time=0.8)
        you1 = pi_chat.place(msg("You", DIM, ["My boss Sara says:", "no deploys on Tuesdays."]), gap=0.3)
        self.play(FadeIn(you1[0]), AddTextLetterByLetter(you1[1][0], time_per_char=0.035),
                  run_time=0.8)
        self.play(AddTextLetterByLetter(you1[1][1], time_per_char=0.035))
        pi1 = pi_chat.place(msg("Pi", PI, ["Got it. I'll remember that."]))
        self.play(FadeIn(pi1, shift=UP * 0.1), run_time=0.5)
        self.wait(0.5)

        # learned: two facts drop into memory (copies of the message fly down)
        f1, f2 = fact("person", "Sara is your boss"), fact("rule", "No deploys on Tuesdays (Sara)")
        VGroup(f1, f2).arrange(RIGHT, buff=0.4).move_to(mem_box.get_center() + DOWN * 0.22)
        ghost = you1[1].copy()
        self.play(Transform(ghost, VGroup(f1, f2)), mem_empty.animate.set_opacity(0), run_time=1.0,
                  rate_func=smooth)
        self.remove(ghost)
        self.add(f1, f2)
        self.play(Indicate(mem_box, color=BRAIN, scale_factor=1.02), run_time=0.6)
        self.wait(0.6)

        # Tuesday: Claude Code (Pi dims but stays readable)
        cc_win = window("Claude Code", "Tuesday", CLAUDE, RIGHT * 3.45 + UP * 0.75)
        cc_chat = Chat(cc_win)
        self.play(pi_win.animate.set_opacity(0.45), you1.animate.set_opacity(0.45), pi1.animate.set_opacity(0.45),
                  FadeIn(cc_win, shift=UP * 0.2), run_time=0.8)
        you2 = cc_chat.place(msg("You", DIM, ["Deploy the API."]), gap=0.3)
        self.play(FadeIn(you2[0]), AddTextLetterByLetter(you2[1][0], time_per_char=0.04), run_time=0.7)

        # thinking: pulsing star + dots, then it becomes the recall call
        think = cc_chat.place(t("✻ Thinking", CLAUDE, SIZE), gap=0.12)
        self.play(FadeIn(think), run_time=0.3)
        for _ in range(3):
            self.play(think.animate.set_opacity(0.35), run_time=0.3)
            self.play(think.animate.set_opacity(1), run_time=0.3)
        call = t("● recall(\"deploy\")", BRAIN, SIZE).move_to(think, aligned_edge=LEFT)
        self.play(Transform(think, call), run_time=0.4)

        r1, r2 = t("  ↳ Sara is your boss", DIM, 23), t("  ↳ No deploys on Tuesdays (Sara)", DIM, 23)
        cc_chat.place(r1, gap=0.08)
        cc_chat.place(r2, gap=0.3)
        self.play(Indicate(f1, color=BRAIN), Indicate(f2, color=BRAIN), run_time=0.6)
        self.play(LaggedStart(Transform(f1.copy(), r1), Transform(f2.copy(), r2), lag_ratio=0.3), run_time=1.0)

        ans = cc_chat.place(msg("Claude", CLAUDE, ["It's Tuesday. Sara said no deploys.",
                                                    "Schedule it for Wednesday?"]))
        self.play(FadeIn(ans[0]), run_time=0.3)
        self.play(AddTextLetterByLetter(ans[1][0], time_per_char=0.03))
        self.play(AddTextLetterByLetter(ans[1][1], time_per_char=0.03))
        self.wait(0.6)

        # everything stays; the tagline lands on top
        self.play(FadeIn(tag, shift=DOWN * 0.15), run_time=0.8)
        self.wait(3.0)
