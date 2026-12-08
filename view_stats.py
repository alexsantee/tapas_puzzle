import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os


def parse_txt_file(text):
    text = text.split("\n\n")[0]
    stats_dict = {}
    for stat in text.split("\n"):
        k, v = stat.split(":")
        if k == "strategy":
            if v == " pilot":
                stats_dict[k] = 0
            elif v == " num_hints":
                stats_dict[k] = 1
            else:
                print(v)
                exit()

        else:
            if v != " None":
                stats_dict[k] = float(v)
            else:
                stats_dict[k] = float("nan")
    return stats_dict


def get_stats_from_challenge_name(challenge, BASEDIR):
    variations = filter(lambda s: s[-4:] == ".txt",
                        os.listdir(f"{BASEDIR}/{challenge}"))
    variations = sorted(map(lambda s: s[:-4], variations))
    data = []
    for variation in variations:
        with open(f"{BASEDIR}/{challenge}/{variation}.txt", "rt") as fp:
            results = fp.read()
        stats = parse_txt_file(results)
        guesses = np.load(f"{BASEDIR}/{challenge}/{variation}_possible_guesses.npy")
        if guesses.size > 0:
            stats["start_guesses"] = guesses[0]
        else:
            stats["start_guesses"] = 0
        stats["puzzle"] = challenge
        data.append(stats)
    return data


if __name__ == "__main__":
    BASEDIR = "./stats/"
    BOARDSDIR = "./boards/gridpuzzle/"
    challenges = sorted(os.listdir(BASEDIR))
    data = []

    puzzle_to_diff = {}
    diff_to_num = {"easy": 1, "medium": 2, "hard": 3}
    for diff_size in sorted(os.listdir(BOARDSDIR)):
        diff, size = diff_size.split("-")
        for puzzle in sorted(os.listdir(f"{BOARDSDIR}/{diff_size}/")):
            if len(puzzle) == 9:
                puzzle_to_diff[puzzle[:5]] = diff_to_num[diff]

    for challenge in challenges:
        data.extend(get_stats_from_challenge_name(challenge, BASEDIR))

    df = pd.DataFrame(data)
    # # drop regretful limit step depth
    # df.drop(df[~df["max_backtrack"].isna()].index, inplace=True)
    # df.drop("max_backtrack", axis=1, inplace=True)  # constant

    df["area"] = df["n_rows"]*df["n_cols"]
    df.drop(["n_rows", "n_cols"], axis=1, inplace=True)  # uses only area
    df["max_backtrack"].fillna(1e4, inplace=True)  # no backtrack = maximum
    df["temperature"].fillna(0.0, inplace=True)  # None temperature = zero
    df.replace(1e12, 100.0, inplace=True)  # 1e12 too big, is random moves
    df.drop("max_total_steps", axis=1, inplace=True)  # constant
    df.drop("seed", axis=1, inplace=True)  # meaningless
    df["hint_per_area"] = df["n_numbered_cells"]/df["area"]
    df["steps_per_second"] = df["total_steps"]/df["time"]
    df.drop("max_backtrack", axis=1, inplace=True)  # meaningless

    def p_to_d(x):
        if x in puzzle_to_diff.keys():
            return puzzle_to_diff[x]
        return 4.0
    df["difficulty"] = df["puzzle"].apply(p_to_d)
    df.drop("puzzle", axis=1, inplace=True)  # change to difficulty

    # take log of measurements that span over orders of magnitude
    # remove redundant measurements highly correlated to time
    df["temperature_log"] = np.log10(1e-6+df["temperature"])
    df.drop("temperature", axis=1, inplace=True)
    # df["total_steps_log"] = np.log10(1+df["total_steps"])
    df.drop("total_steps", axis=1, inplace=True)
    # df["n_backtracks_log"] = np.log10(1+df["n_backtracks"])
    df.drop("n_backtracks", axis=1, inplace=True)
    # df["n_backtrack_reset_log"] = np.log10(1+df["n_backtrack_reset"])
    df.drop("n_backtrack_reset", axis=1, inplace=True)
    # df["repeated_states_log"] = np.log10(1+df["repeated_states"])
    df.drop("repeated_states", axis=1, inplace=True)
    df["time_log"] = np.log10(1e-6+df["time"])
    df.drop("time", axis=1, inplace=True)

    print(df.iloc[0])
    print(len(df), "total results")

    def plot_stats(df):
        correlation = df.corr()
        mask = np.triu(np.ones_like(correlation, dtype=bool))
        sns.heatmap(np.abs(correlation), annot=correlation, fmt=".3f",
                    cmap="Greys", mask=mask, vmin=0.0, vmax=1.0)
        plt.tight_layout()
        plt.show()
        sns.pairplot(df, hue="difficulty", palette={1.0: "g", 2.0: "y", 3.0: "r", 4.0: "gray"},
                     plot_kws={'alpha': 0.1}, corner=True)
        plt.tight_layout()
        plt.show()
        sns.pairplot(df, hue="strategy", palette={0: "b", 1: "k"},
                     plot_kws={'alpha': 0.1}, corner=True)
        plt.tight_layout()
        plt.show()

    pilot = df[df["strategy"] == 0]
    num_hints = df[df["strategy"] == 1]

    pilot.drop("strategy", axis=1, inplace=True)
    num_hints.drop("strategy", axis=1, inplace=True)

    to_plot = [("all", df), ("pilot", pilot), ("hints", num_hints)]
    for name, df in to_plot:
        print(f"{len(df)} items in {name}:")
        plot_stats(df)
