import tapa_engine as tp
import numpy as np
import random
from queue import Queue
from collections import Counter
from itertools import combinations, permutations

unroll_order = [(-1, -1), (-1, 0), (-1, 1), (0, 1),
                (1, 1), (1, 0), (1, -1), (0, -1)]


def hash_state(state):
    h = "".join(state[1:-1, 1:-1].flatten().astype(np.str_))
    return h


def is_valid_state(field, sure_filled, sure_unfilled):
    # Check if makes 2x2 block
    blocks =  sure_filled.copy()[:-1, :-1]
    blocks &= sure_filled[1:, :-1]
    blocks &= sure_filled[:-1, 1:]
    blocks &= sure_filled[1:, 1:]
    if blocks.any():
        # print("FILLING MAKES BLOCK")
        return False

    # Check if covers number cell at impossible to fill
    for i, row in enumerate(field.field):
        for j, cell in enumerate(row):
            if cell:
                # if neighborhood is filled stop
                if (sure_filled[i:i+3, j:j+3] | sure_unfilled[i:i+3, j:j+3]).all():
                    continue

                # unroll number neighborhood
                unrolled_filled = np.empty((8), dtype=np.uint8)
                unrolled_unfilled = np.empty((8), dtype=np.uint8)
                for n, step in enumerate(unroll_order):
                    di, dj = step
                    unrolled_filled[n] = sure_filled[i+1+di, j+1+dj]
                    unrolled_unfilled[n] = sure_unfilled[i+1+di, j+1+dj]

                # intersection of possible guesses
                guesses = get_guess_intersection(cell, unrolled_filled, unrolled_unfilled)

                if guesses is None:
                    # print("FILLING COULD NEVER SOLVE CELL", cell)
                    return False
    # Passes all checks
    return True

def get_neighborhood_count(unrolled):
    # counts contiguous section sizes
    counts = []
    count = 0
    k = 0
    while k < 8:
        if unrolled[k] == 0 and count > 0:
            counts.append(count)
            count = 0
        elif unrolled[k] == 1:
            count += 1
        k += 1
    if count > 0:
        if unrolled[0] and count != 8:  # wraps addition
            counts[0] += count
        else:
            counts.append(count)
    return Counter(counts)


intersection_memoization = {}
def get_guess_intersection(cell, unrolled_filled, unrolled_unfilled):
    # memoization as it takes long
    key = str(sorted(cell)).encode() + unrolled_filled.data.tobytes() + unrolled_unfilled.data.tobytes()
    if key in intersection_memoization.keys():
        return intersection_memoization[key]

    # enumerate all valid fillings (can it be less messy?)
    guesses = []
    N = len(cell)
    fillable = np.where(unrolled_unfilled == 0)[0]
    all_starts_list = combinations(fillable, N)
    for starts_list in all_starts_list:
        for starts in permutations(starts_list):
            try_vec = unrolled_filled.copy()
            is_valid = True
            for k, n in enumerate(cell):
                for delta in range(n):
                    try_vec[(starts[k]+delta) % 8] = 1
                    if unrolled_unfilled[(starts[k]+delta) % 8]:
                        is_valid = False
                        break
            if Counter(cell) != get_neighborhood_count(try_vec):
                is_valid = False
            if is_valid:
                guesses.append(try_vec)

    # get intersection for all valid guesses
    if guesses:
        intersection = np.ones((8), dtype=np.uint8)
        for guess in guesses:
            intersection &= guess
    else:
        intersection = None

    intersection_memoization[key] = intersection
    return intersection


def get_cell_counts(unrolled_filled):
    counts = []
    count = 0
    k = 0
    while k < 8:
        if unrolled_filled[k] == 0 and count > 0:
            counts.append(count)
            count = 0
        elif unrolled_filled[k] == 1:
            count += 1
        k += 1
    if count > 0:
        if unrolled_filled[0] and count != 8:  # wraps addition
            counts[0] += count
        else:
            counts.append(count)

    return counts


def optimize_move(field, sure_filled, sure_unfilled):
    # memoization may help here
    sure_filled = sure_filled.copy()
    sure_unfilled = sure_unfilled.copy()

    # Run optimizitions iteratively untill not possible anymore
    is_changed = True
    num_iterations = 0
    while is_changed:
        num_iterations += 1
        is_changed = False

        # Enumerate all number cells
        for i, row in enumerate(field.field):
            for j, cell in enumerate(row):
                if cell:
                    # if neighborhood is filled stop
                    if (sure_filled[i:i+3, j:j+3] | sure_unfilled[i:i+3, j:j+3]).all():
                        # print("Skipped", cell, "as it's solved")
                        continue

                    # unroll number neighborhood
                    unrolled_filled = np.empty((8), dtype=np.uint8)
                    unrolled_unfilled = np.empty((8), dtype=np.uint8)
                    for n, step in enumerate(unroll_order):
                        di, dj = step
                        unrolled_filled[n] = sure_filled[i+1+di, j+1+dj]
                        unrolled_unfilled[n] = sure_unfilled[i+1+di, j+1+dj]

                    # intersection of possible guesses
                    intersection = get_guess_intersection(cell, unrolled_filled, unrolled_unfilled)
                    if intersection is not None:
                        for n, step in enumerate(unroll_order):
                            di, dj = step
                            if intersection[n] and sure_filled[i+1+di, j+1+dj] == 0:
                                sure_filled[i+1+di, j+1+dj] = 1
                                is_changed = True

                    # print(f"{cell} initial state:")
                    # print(f"filled:   {unrolled_filled}")
                    # print(f"unfilled: {unrolled_unfilled}")
                    # print("Starts:", starts)
                    # print("Guesses:", guesses)
                    # print("Intersection:", intersection)
                    # input()

                    # if cell satisfied mark sure_unfilled
                    unrolled_filled = np.empty((8), dtype=np.uint8)
                    for n, step in enumerate(unroll_order):
                        di, dj = step
                        unrolled_filled[n] = sure_filled[i+1+di, j+1+dj]
                    counts = get_cell_counts(unrolled_filled)
                    if not counts:
                        counts = [0]
                    if Counter(cell) == Counter(counts):
                        sure_unfilled[i:i+3, j:j+3] = np.logical_not(sure_filled[i:i+3, j:j+3]).astype(np.uint8)
                        is_changed = True

                    # print()
                    # print(sure_filled)
                    # print()
                    # print(sure_unfilled)
                    # input()  # stops for each cell analysis

        # if filling makes 2x2 square, mark remainder as sure_unfilled
        blocks = sure_filled.copy().astype(np.uint8)[:-1, :-1]
        blocks += sure_filled[1:, :-1]
        blocks += sure_filled[:-1, 1:]
        blocks += sure_filled[1:, 1:]
        blocks_pos = np.where(blocks == 3)
        for k, l in zip(*blocks_pos):
            if (sure_unfilled[k:k+2, l:l+2] != np.logical_not(sure_filled[k:k+2, l:l+2])).any():
                sure_unfilled[k:k+2, l:l+2] = np.logical_not(sure_filled[k:k+2, l:l+2])
                # print(f"({k}, {l}) blocked as would make a 2x2 square")
                is_changed = True

        # print("Iteration finished\n")

        # print(field)
        # print()
        # print(sure_filled)
        # print()
        # print(sure_unfilled)
        # print()
        # input()  # stops for each engine iteration

    return sure_filled, sure_unfilled, num_iterations


def find_solution(field, rand_seed=None, max_backtrack=None,
                  max_total_steps=None, temperature=1.0, strategy="pilot"):
    random.seed(rand_seed)
    # dict for gathering statistics
    stats = {
            "n_numbered_cells": 0,
            "n_rows": field.n_rows,
            "n_cols": field.n_cols,
            "total_steps": 0,
            "n_backtracks": 0,
            "n_backtrack_reset": 0,
            "seed": rand_seed,
            "max_backtrack": max_backtrack,
            "max_total_steps": max_total_steps,
            "temperature": temperature,
            "repeated_states": 0,
            "stack_depths": [],
            "cells_filled": [],
            "possible_guesses": [],
            "optimize_iterations": [],
            "strategy": strategy,
            }
    assert strategy in ["pilot", "num_hints"]
    start_time = time.time()
    # create boards with padding to avoid border effects
    dtype = np.uint8
    sure_filled = np.zeros((field.n_rows+2, field.n_cols+2), dtype=dtype)
    sure_unfilled = np.zeros((field.n_rows+2, field.n_cols+2), dtype=dtype)

    # padded region can't be filled
    sure_unfilled[0, :] = 1
    sure_unfilled[-1, :] = 1
    sure_unfilled[:, 0] = 1
    sure_unfilled[:, -1] = 1

    num_hints = np.zeros((field.n_rows+2, field.n_cols+2), dtype=dtype)
    # numbered region can't be filled
    for i, row in enumerate(field.field):
        for j, col in enumerate(row):
            if col:
                sure_unfilled[i+1, j+1] = 1
                stats["n_numbered_cells"] += 1
                num_hints[i:i+3, j:j+3] += 1

    # run deterministic engine since starting state
    sure_filled, sure_unfilled, opt_iter = optimize_move(field, sure_filled, sure_unfilled)
    field.solution = sure_filled[1:-1, 1:-1]
    stats["optimize_iterations"].append(opt_iter)
    # input()  # wait for enter
    visited = set()

    # # BFS on game tree
    # search_queue = Queue()
    # search_queue.put((sure_filled, sure_unfilled))
    # # Mark root as visited
    # visited.add(hash_state(sure_filled))
    # while not field.check_solution() and not search_queue.empty():
    #     print("\33[H\33[2J\33[3J", end="")  # clear screen
    #     print(f"Queue size = {search_queue.qsize()}")
    #     fill, unfill = search_queue.get()
    #     field.solution = fill[1:-1, 1:-1]
    #     print(field)
    #     print()
    #     print(unfill[1:-1, 1:-1])
    #     print("\n")

    #     # get current state
    #     sure_filled, sure_unfilled = fill, unfill

    #     # Add UNVISITED next steps to queue
    #     available_spots = np.logical_and(sure_unfilled == 0, sure_filled == 0)
    #     x, y = np.where(available_spots)
    #     available_spots = list(zip(x, y))
    #     shuffle(available_spots)
    #     for i, j in available_spots:
    #         sure_filled[i, j] = 1
    #         if is_valid_state(field, sure_filled, sure_unfilled):
    #             optimized_filled, _ = optimize_move(field, sure_filled, sure_unfilled)
    #             if hash_state(optimized_filled) not in visited:
    #                 visited.add(hash_state(sure_filled))
    #                 search_queue.put((sure_filled.copy(), sure_unfilled.copy()))
    #             else:
    #                 print("Aleady Visited!", hash_state(sure_filled))
    #         sure_filled[i, j] = 0

    #     field.solution = sure_filled[1:-1, 1:-1]

    #     # input()

    # DFS on game tree
    search_stack = [(sure_filled, sure_unfilled)]
    while not field.check_solution() and search_stack:  # solved or all explored
        stats["stack_depths"].append(len(search_stack))
        # print("\33[H\33[2J\33[3J", end="")  # clear screen
        # print(f"Stack size = {len(search_stack)}")
        # fill, unfill = search_stack[-1]
        # field.solution = fill[1:-1, 1:-1]
        # print(field)
        # print()
        # print(unfill[1:-1, 1:-1])
        # print("\n")

        # Look at current state from stack top
        cur_state = search_stack[-1]
        sure_filled = cur_state[0].copy()
        sure_unfilled = cur_state[1].copy()
        stats["cells_filled"].append(np.sum(sure_filled))

        # Mark state as visited
        visited.add(hash_state(sure_filled))

        # Find UNVISITED next steps
        # (for less memory add guesses to stack and pop, can repeat states)
        available_spots = np.logical_and(sure_unfilled == 0, sure_filled == 0)
        x, y = np.where(available_spots)
        available_spots = list(zip(x, y))
        guesses = []
        fill_count = []
        total_optimize_iterations = 0
        for i, j in available_spots:
            if strategy == "pilot":
                sure_filled[i, j] = 1
                if is_valid_state(field, sure_filled, sure_unfilled):
                    optimized_filled, _, opt_iter = optimize_move(field, sure_filled, sure_unfilled)
                    total_optimize_iterations += opt_iter
                    if hash_state(optimized_filled) not in visited:
                        guesses.append((i, j))
                        fill_count.append(np.sum(optimized_filled))
                    else:
                        # print("Aleady Visited!", hash_state(sure_filled))
                        stats["repeated_states"] += 1
                sure_filled[i, j] = 0
            else:  # strategy == "num_hints":
                guesses.append((i, j))
                fill_count.append(num_hints[i, j])

        # print(field)
        # print("Guesses:", guesses)
        # print(fill_count)

        stats["possible_guesses"].append(len(guesses))
        if not guesses:  # if no more guesses backtrack
            search_stack.pop()
            stats["n_backtracks"] += 1
            stats["optimize_iterations"].append(total_optimize_iterations)

            # reset if backtracked too much
            if max_backtrack is not None and stats["n_backtracks"] > max_backtrack:
                stats["n_backtracks"] = 0
                stats["n_backtrack_reset"] += 1
                visited = set()
                search_stack = search_stack[:1]

            # print("Backtrack!")
        else:  # if any guess left use them (how to choose here is key!!!)
            stats["total_steps"] += 1
            if max_total_steps is not None and stats["total_steps"] > max_total_steps:
                end_time = time.time()
                stats["time"] = end_time - start_time
                return None, stats

            # select randomly prefering what fills the board the most
            # weights = fill_count
            if temperature is not None:
                max_fill, min_fill = np.max(fill_count), np.min(fill_count)
                fill_count_norm = ( fill_count-min_fill ) / (max_fill-min_fill+1e-6)
                weights = np.exp(np.array(fill_count_norm)/temperature)  # Softmax
                guess = random.choices(guesses, weights=weights)[0]
            else:  # Temperature is None, get guess deterministically as max
                guess = guesses[np.argmax(fill_count)]
            # print(f"New Guess: {guess}")
            sure_filled[guess] = 1
            sure_filled, sure_unfilled, opt_iter = optimize_move(field, sure_filled, sure_unfilled)
            total_optimize_iterations += opt_iter
            stats["optimize_iterations"].append(total_optimize_iterations)
            search_stack.append((sure_filled, sure_unfilled))
            field.solution = sure_filled[1:-1, 1:-1]

        # input()  # wait for enter

    # sanity check for contradicting state
    assert not (sure_filled & sure_unfilled).any(), "Square is both filled and sure to be unfilled"

    end_time = time.time()
    stats["time"] = end_time - start_time
    if field.check_solution():
        return field, stats
    else:  # if no solution found return none
        return None, stats


if __name__ == "__main__":

    import os
    import json
    import signal
    import time
    import matplotlib.pyplot as plt

    def timeout_handler(signum, frame):
        raise RuntimeError("TIMEOUT")
    signal.signal(signal.SIGALRM, timeout_handler)

    BASE = "./boards/gridpuzzle"
    difficulties = [
            'easy-6', 'easy-7', 'easy-8', 'easy-9', 'easy-10', 'easy-12',
            'medium-6', 'medium-7', 'medium-8', 'medium-9', 'medium-10', 'medium-12',
            'hard-6', 'hard-7', 'hard-8', 'hard-9', 'hard-10', 'hard-12',
            ]

    # # challenges = os.listdir(f"{BASE}/{difficulties[0]}")

    # # field_file = f"{BASE}/hard-12/g7zx0.txt"
    # field_file = f"{BASE}/hard-6/9nyk0.txt"
    # # field_file = f"{BASE}/hard-6/15ew0.txt"
    # # field_file = "./boards/debug/simple6x6.txt"
    # # field_file = "./boards/debug/trivial3x3.txt"

    # with open(field_file, "rt") as fp:
    #     raw_field = fp.read()
    # field = tp.tapa_field(tp.parse_field(raw_field))
    # print("\33[H\33[2J\33[3J", end="")  # clear screen
    # print(field)
    # solution, stats = find_solution(field, rand_seed=42)  # , max_backtrack=100)
    # print("\33[H\33[2J\33[3J", end="")  # clear screen
    # print(solution)
    # for k, v in stats.items():
    #     if not isinstance(v, list):
    #         print(f"{k}: {v}")
    #     else:
    #         plt.plot(v)
    #         plt.title(k)
    #         plt.ylim(0)
    #         plt.savefig(f"plots/{k}.png")
    #         plt.close()
    #         # plt.show()
    # exit()

    variations = [
            {"rand_seed": 42, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1e12},
            {"rand_seed": 43, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1e12},
            {"rand_seed": 44, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1e12},

            {"rand_seed": 42, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 10},
            {"rand_seed": 43, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 10},
            {"rand_seed": 44, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 10},

            {"rand_seed": 42, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1.0},
            {"rand_seed": 43, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1.0},
            {"rand_seed": 44, "strategy": "num_hints", "max_backtrack": None, "max_total_steps": 10_000, "temperature": 1.0},

            {"rand_seed": 42, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},
            {"rand_seed": 43, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},
            {"rand_seed": 44, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},

            {"rand_seed": 42, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1e12},
            {"rand_seed": 43, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1e12},
            {"rand_seed": 44, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1e12},

            {"rand_seed": 42, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 10},
            {"rand_seed": 43, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 10},
            {"rand_seed": 44, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 10},

            {"rand_seed": 42, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1.0},
            {"rand_seed": 43, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1.0},
            {"rand_seed": 44, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": 1.0},

            {"rand_seed": 42, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},
            {"rand_seed": 43, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},
            {"rand_seed": 44, "strategy": "pilot", "max_backtrack": None, "max_total_steps": 1_000, "temperature": None},
            ]
    # difficulties = ["easy-6", "hard-12"]
    fields = []
    for diff in difficulties:
        challenges = [f"{BASE}/{diff}/{s}" for s in
                      os.listdir(f"{BASE}/{diff}/") if len(s) == 9]
        challenges.sort()
        times = []
        for field_file in challenges:
            field_id = field_file[-9: -4]
            with open(field_file, "rt") as fp:
                raw_field = fp.read()
            field = tp.tapa_field(tp.parse_field(raw_field))
            fields.append((field, field_id, diff))

    with open("./boards/huggingface-boards.txt", "rt") as fp:
        boards = json.load(fp)
    diff = "hf"
    num_unknown = 0
    for board in boards:
        field, field_id = tp.parse_field_json(board)
        has_unknown = False
        for row in field:
            for cell in row:
                if "?" in cell:
                    has_unknown = True
        if not has_unknown:
            field = tp.tapa_field(field)
            fields.append((field, field_id, diff))
        else:
            num_unknown += 1
    print(f"Skipped {num_unknown} boards with unknown numbers")

    for field, field_id, diff in fields:
        for var_num, variation in enumerate(variations):
            print(f"Trying {field_id} ({diff}) with {variation}:")
            solution, stats = None, None
            try:
                # signal.alarm(120)
                solution, stats = find_solution(field, **variation)
                # signal.alarm(0)
            except RuntimeError:
                print("TIMEOUT\n")

            os.makedirs(f"stats/{field_id}", exist_ok=True)
            text_stats = ""
            if solution is not None:
                for k, v in stats.items():
                    if type(v) is not list:
                        text_stats += f"{k}: {v}\n"
                    else:
                        # save vector
                        v_np = np.array(v)
                        np.save(f"stats/{field_id}/var{var_num}_{k}.npy", v_np)
                        # # save plot
                        # plt.plot(v)
                        # plt.title(k)
                        # plt.ylim(0)
                        # plt.savefig(f"stats/{field_id}/var{var_num}_{k}.png")
                        # plt.close()
                with open(f"stats/{field_id}/var{var_num}.txt", "wt") as fp:
                    fp.write(
                            text_stats + "\n" +
                            str(solution.solution) + "\n" +
                            str(solution)
                            )
            else:
                print("max_total_steps exceeded")
                print(stats["time"])
