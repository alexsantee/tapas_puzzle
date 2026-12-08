import tapa_engine as tp
import numpy as np


def find_solution(field):
    # create boards with padding to avoid border effects
    dtype = np.uint8
    sure_filled = np.zeros((field.n_rows+2, field.n_cols+2), dtype=dtype)
    sure_unfilled = np.zeros((field.n_rows+2, field.n_cols+2), dtype=dtype)

    # padded region can't be filled
    sure_unfilled[0, :] = 1
    sure_unfilled[-1, :] = 1
    sure_unfilled[:, 0] = 1
    sure_unfilled[:, -1] = 1

    # numbered region can't be filled
    for i, row in enumerate(field.field):
        for j, col in enumerate(row):
            if col:
                sure_unfilled[i+1, j+1] = 1

    # DFS on game tree
    guessable_spots = np.logical_and(sure_unfilled == 0, sure_filled == 0)
    x_guesses, y_guesses = np.where(guessable_spots)
    guesses = list(zip(x_guesses, y_guesses))
    guesses.sort()
    search_stack = [(sure_filled, sure_unfilled, guesses)]
    while not field.check_solution() and search_stack:  # solved or all explored
        print("\33[H\33[2J\33[3J")  # clear screen
        print(f"Stack size = {len(search_stack)}")
        fill, unfill, guesses = search_stack[-1]
        field.solution = fill[1:-1, 1:-1]
        print(field)
        print()
        print(unfill)
        print()
        print(guesses)
        print("\n")

        # Look at current state from stack top
        cur_state = search_stack[-1]
        sure_filled = cur_state[0].copy()
        sure_unfilled = cur_state[1].copy()
        if not cur_state[2]:  # if no more guesses backtrack
            search_stack.pop()
            print("Backtrack!")
        else:  # if any guess left use it
            guess = cur_state[2].pop()  # remove guess from list
            # Follow guess
            sure_filled[guess] = 1
            # Prepare new guesses for next state
            guessable_spots = np.logical_and(sure_unfilled == 0, sure_filled == 0)
            x_guesses, y_guesses = np.where(guessable_spots)
            guesses = list(zip(x_guesses, y_guesses))
            guesses.sort()
            search_stack.append((sure_filled, sure_unfilled, guesses))
            field.solution = sure_filled[1:-1, 1:-1]

        input()

    # sanity check for contradicting state
    if (sure_filled & sure_unfilled).any():
        raise RuntimeError("Square is both filled and sure to be unfilled")

    if not search_stack:  # exhaustive search finished without result
        raise RuntimeError("Board has no Solution")
    else:  # left while due to finding solution
        return field


if __name__ == "__main__":
    # import os
    BASE = "./boards/gridpuzzle"
    # difficulties = os.listdir(BASE)
    # challenges = os.listdir(f"{BASE}/{difficulties[0]}")

    # field_file = f"{BASE}/easy-6/65gyq.txt"
    field_file = "./boards/debug/trivial2x3.txt"

    with open(field_file, "rt") as fp:
        raw_field = fp.read()
    field = tp.tapa_field(tp.parse_field(raw_field))
    print(field)
    solution = find_solution(field)
    print(solution)
