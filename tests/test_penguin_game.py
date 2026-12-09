# -*- coding: utf-8 -*-
"""Тесты игры. Запуск: python3 -m unittest discover -s tests -v"""

import os
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import penguin_game as game


class CanvasTests(unittest.TestCase):
    def test_text_and_clipping(self):
        canvas = game.Canvas(10, 3)
        canvas.text(1, 1, "abc")
        self.assertEqual(canvas.plain_lines()[1], " abc      ")
        canvas.text(9, 1, "XYZ")
        self.assertEqual(canvas.plain_lines()[1], " abc     X")
        self.assertEqual(len(canvas.plain_lines()), 3)

    def test_box_and_fill(self):
        canvas = game.Canvas(8, 5)
        canvas.box(0, 0, 8, 5, fill_style="X")
        lines = canvas.plain_lines()
        self.assertEqual(len(lines[0]), 8)
        self.assertEqual(lines[0][0], game.UI["tl"])
        self.assertEqual(lines[0][-1], game.UI["tr"])
        self.assertEqual(lines[4][0], game.UI["bl"])
        self.assertEqual(lines[2][1], " ")
        self.assertEqual(lines[2][-2], " ")

    def test_render_plain_has_no_ansi(self):
        canvas = game.Canvas(4, 2)
        canvas.text(0, 0, "ok", game.S_RED)
        self.assertNotIn("\x1b", canvas.render(False))

    def test_render_color_has_ansi(self):
        canvas = game.Canvas(4, 1)
        canvas.text(0, 0, "ok", game.S_RED)
        self.assertIn("\x1b[", canvas.render(True))


class TextAndLayoutTests(unittest.TestCase):
    def test_wrap_text(self):
        lines = game.wrap_text("один два три четыре", 7)
        self.assertTrue(all(len(line) <= 7 for line in lines))
        self.assertEqual(" ".join(lines), "один два три четыре")

    def test_bar_text(self):
        self.assertEqual(game.bar_text(0, 100, 10), game.UI["empty"] * 10)
        self.assertEqual(game.bar_text(100, 100, 10), game.UI["full"] * 10)
        mixed = game.bar_text(50, 100, 10)
        self.assertEqual(len(mixed), 10)
        self.assertIn(game.UI["full"], mixed)
        self.assertIn(game.UI["empty"], mixed)

    def test_hearts(self):
        self.assertEqual(game.hearts_text(2), game.UI["heart"] * 2 +
                         game.UI["heart0"])
        self.assertEqual(game.hearts_text(9), game.UI["heart"] * 3)

    def test_page_fits_width(self):
        for width, height in ((60, 20), (80, 24), (120, 40)):
            term = game.Term(width=width, height=height, color=False)
            page = game.build_page(
                term,
                title="СОБЫТИЕ 1 / 5",
                subtitle="Метель · зима в колонии",
                body=[
                    ("bar", "Тепло", 70, 100, 18, game.S_GOLD),
                    ("bar", "Силы", 70, 100, 18, game.S_GREEN),
                    ("bar", "Яйцо", 100, 100, 18, game.S_CYAN),
                    None,
                    ("text", "Налетает метель: -50 °C, ветер до 150 км/ч. "
                             "Что делаешь?", game.S_WHITE),
                    None,
                    ("opt", 1, "Встаю в плотную кучу вместе со всеми"),
                    ("opt", 2, "Стою один: у меня же толстый слой жира"),
                    ("opt", 3, "Ухожу к морю искать рыбу"),
                ])
            self.assertLessEqual(page.w, width - 1)
            self.assertTrue(all(len(line) == page.w
                                for line in page.plain_lines()))
            self.assertGreaterEqual(page.h, 6)

    def test_page_is_tall_enough(self):
        term = game.Term(width=60, height=20, color=False)
        page = game.build_page(term, title="Тест", body=["Строка"])
        self.assertGreaterEqual(page.h, 6)
        self.assertIn("Тест", "\n".join(page.plain_lines()))

    def test_adaptive_dims_fit_terminal(self):
        for width, height in ((60, 20), (80, 24), (120, 40)):
            term = game.Term(width=width, height=height, color=False)
            dw, dh = game.dive_dims(term)
            self.assertLessEqual(dw * 3 + 2, width - 1)
            self.assertLessEqual(dh + 6, height - 1)
            sw, sh = game.slalom_dims(term)
            self.assertLessEqual(sw + 2, width - 1)
            self.assertLessEqual(sh + 5, height - 1)
            fw, fh = game.floe_dims(term)
            self.assertLessEqual(fw + 2, width - 1)
            self.assertLessEqual(fh + 5, height - 1)
            dw2, dh2 = game.dance_dims(term)
            self.assertLessEqual(dw2 + 2, width - 1)
            self.assertLessEqual(dh2 + 5, height - 1)
            cw, ch = game.cave_dims(term)
            self.assertLessEqual(cw * 2 + 3, width - 1)
            self.assertLessEqual(ch * 2 + 1 + 8, height - 1)


class ScoreTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(game.normalize(0, 100), 0)
        self.assertEqual(game.normalize(50, 100), 50)
        self.assertEqual(game.normalize(200, 100), 100)
        self.assertEqual(game.normalize(5, 0), 0)

    def test_rank(self):
        self.assertEqual(game.rank_for(900)[0], "Император Антарктиды")
        self.assertEqual(game.rank_for(800)[0], "Император Антарктиды")
        self.assertEqual(game.rank_for(700)[0], "Опытный пингвин-папа")
        self.assertEqual(game.rank_for(500)[0], "Пингвин Адели")
        self.assertEqual(game.rank_for(0)[0], "Пушистый птенец")

    def test_level_scores_are_bounded(self):
        scores = [
            game.score_dive(8, 3),
            game.score_slalom(1.0, 3, 5),
            game.score_cave(3, 3, 3),
            game.score_watch(10, 3, 10),
            game.score_floe(1.0, 3, 4),
            game.score_dance(2600, 2600),
            game.score_quiz(10, 10),
        ]
        for score in scores:
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)
        self.assertEqual(scores[0], 100)
        self.assertEqual(scores[-1], 100)


class DataTests(unittest.TestCase):
    def test_quiz_data(self):
        self.assertGreaterEqual(len(game.QUIZ), 9)
        for question, options, correct, fact in game.QUIZ:
            self.assertTrue(question)
            self.assertGreaterEqual(len(options), 2)
            self.assertTrue(0 <= correct < len(options))
            self.assertTrue(fact)
            self.assertEqual(len(set(options)), len(options))

    def test_quiz_options_are_similar_length(self):
        """Правильный ответ не должен выделяться длиной среди вариантов."""
        for question, options, correct, _fact in game.QUIZ:
            lengths = [len(option) for option in options]
            self.assertLessEqual(max(lengths) - min(lengths), 8, question)

    def test_choice_events(self):
        for events in (game.EVENTS, game.FOG_EVENTS):
            self.assertGreaterEqual(len(events), 5)
            for question, options in events:
                self.assertTrue(question)
                self.assertEqual(len(options), 3)
                flags = [bool(ok) for _, ok, _ in options]
                self.assertEqual(sum(flags), 1)
                for text, ok, feedback in options:
                    self.assertTrue(text)
                    self.assertTrue(feedback)


class MazeTests(unittest.TestCase):
    def test_maze_is_connected(self):
        for seed in range(8):
            rng = random.Random(seed)
            grid = game.make_maze(10, 5, rng)
            h, w = len(grid), len(grid[0])
            self.assertEqual(w % 2, 1)
            self.assertEqual(h % 2, 1)
            self.assertEqual(grid[1][1], " ")
            self.assertEqual(grid[h - 2][w - 2], " ")
            for x in range(w):
                self.assertEqual(grid[0][x], "#")
                self.assertEqual(grid[h - 1][x], "#")
            dist = game.bfs(grid, (1, 1))
            self.assertIn((w - 2, h - 2), dist)
            open_cells = {(x, y) for y in range(h) for x in range(w)
                          if grid[y][x] != "#"}
            self.assertEqual(set(dist), open_cells)

    def test_bfs_simple_grid(self):
        grid = [
            "#####",
            "#   #",
            "# # #",
            "#   #",
            "#####",
        ]
        grid = [list(row) for row in grid]
        dist = game.bfs(grid, (1, 1))
        self.assertEqual(dist[(1, 1)], 0)
        self.assertEqual(dist[(3, 3)], 4)
        self.assertNotIn((2, 2), dist)

    def test_place_chicks(self):
        for seed in range(5):
            rng = random.Random(seed)
            grid = game.make_maze(9, 5, rng)
            h, w = len(grid), len(grid[0])
            start, exit_ = (1, 1), (w - 2, h - 2)
            dist = game.bfs(grid, start)
            chicks = game.place_chicks(grid, start, exit_, dist, rng)
            self.assertEqual(len(chicks), 3)
            self.assertNotIn(start, chicks)
            self.assertNotIn(exit_, chicks)
            for x, y in chicks:
                self.assertNotEqual(grid[y][x], "#")


class DiveTests(unittest.TestCase):
    def test_seal_moves_towards_player(self):
        seal = [0, 5]
        game.seal_step(seal, 10, 5, 20, 10)
        self.assertEqual(seal, [1, 5])
        seal = [10, 1]
        game.seal_step(seal, 10, 8, 20, 10)
        self.assertEqual(seal, [10, 2])

    def test_seal_cannot_reach_ice(self):
        seal = [5, 1]
        for _ in range(10):
            game.seal_step(seal, 5, 0, 20, 10)
        self.assertGreaterEqual(seal[1], 1)


class SlalomTests(unittest.TestCase):
    def test_spawn_stays_inside_field(self):
        for seed in range(20):
            run = game.SlalomRun(40, 12, seed=seed)
            run.distance = 80
            for _ in range(30):
                run.spawn()
            for obstacle in run.obstacles:
                self.assertGreaterEqual(obstacle.x, 0)
                if obstacle.kind == "crevasse":
                    self.assertGreaterEqual(obstacle.gap_x, 0)
                    self.assertLessEqual(obstacle.gap_x + obstacle.gap_w, 40)
                else:
                    self.assertLess(obstacle.x + obstacle.w, 41)
            run.obstacles = []

    def test_collision_costs_life_and_immune(self):
        run = game.SlalomRun(40, 12, seed=1)
        run.obstacles = [game.Obstacle("rock", run.x - 1, run.h - 3, 3, 2)]
        run.update(1 / 60.0, 0)
        self.assertEqual(run.lives, 2)
        run.obstacles = [game.Obstacle("rock", run.x - 1, run.h - 3, 3, 2)]
        run.update(1 / 60.0, 0)
        self.assertEqual(run.lives, 2)


class DanceTests(unittest.TestCase):
    def test_chart_valid_and_deterministic(self):
        chart1 = game.build_dance_chart(random.Random(1), 20)
        chart2 = game.build_dance_chart(random.Random(1), 20)
        self.assertEqual(chart1, chart2)
        self.assertEqual(len(chart1), 20)
        times = [t for t, _ in chart1]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(0.0 <= lane < 4 for _, lane in chart1))

    def test_judge_windows(self):
        self.assertEqual(game.judge_dance(0.0)[0], "perfect")
        self.assertEqual(game.judge_dance(0.07)[0], "perfect")
        self.assertEqual(game.judge_dance(0.12)[0], "good")
        self.assertEqual(game.judge_dance(0.3)[0], "miss")


class FloeTests(unittest.TestCase):
    def test_floes_are_ordered_and_cover_goal(self):
        for seed in range(20):
            floes = game.build_floes(random.Random(seed), 120)
            self.assertEqual(floes[0].x, 0.0)
            for prev, nxt in zip(floes, floes[1:]):
                self.assertGreaterEqual(nxt.x, prev.x + prev.w + 2.0 - 1e-9)
                self.assertLessEqual(nxt.x - (prev.x + prev.w), 4.9)
            self.assertTrue(any(f.x <= 120 <= f.x + f.w for f in floes))

    def test_autopilot_can_cross(self):
        for seed in range(10):
            run = game.FloeRun(seed=seed)
            for _ in range(12000):
                if run.won or run.dead:
                    break
                jump = False
                if run.on_floe:
                    floe = run.floes[run.current]
                    if floe.x + floe.w - run.x < 0.75:
                        jump = True
                run.update(1 / 60.0, jump)
            self.assertTrue(run.won, "seed=%d lives=%d x=%.2f" %
                            (seed, run.lives, run.x))
            self.assertFalse(run.dead)

    def test_bad_jump_splashes(self):
        run = game.FloeRun(seed=1)
        for _ in range(1000):
            run.update(1 / 60.0, False)
            if run.dead:
                break
        self.assertTrue(run.dead)
        self.assertEqual(run.lives, 0)


class WatchTests(unittest.TestCase):
    def test_window_shrinks_but_has_floor(self):
        windows = [game.watch_window(i) for i in range(10)]
        self.assertEqual(windows, sorted(windows, reverse=True))
        self.assertGreaterEqual(game.watch_window(100), 0.42)


class CompatibilityTests(unittest.TestCase):
    def test_key_layout(self):
        self.assertEqual(game.Keys._norm("ц"), "up")
        self.assertEqual(game.Keys._norm("ф"), "left")
        self.assertEqual(game.Keys._norm("ы"), "down")
        self.assertEqual(game.Keys._norm("в"), "right")
        self.assertEqual(game.Keys._norm("\x1b"), "escape")
        self.assertNotEqual(game.Keys._norm("q"), "escape")
        self.assertNotEqual(game.Keys._norm("й"), "escape")
        self.assertEqual(game.Keys._norm(" "), "space")

    def test_phone_mode_is_gone(self):
        self.assertFalse(hasattr(game, "MOBILE"))
        self.assertFalse(hasattr(game, "narrow"))


if __name__ == "__main__":
    unittest.main()
