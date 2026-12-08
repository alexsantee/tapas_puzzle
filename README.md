# Tapa Solver

This is the repository for the CT-208 class project of 2nd semester 2026 in ITA

`tapa_engine.py` is made to be used as a library and contains functions to parse board files, print boards in ASCII format and check the solution correctness.

The file format for boards and solutions are as follows

```trivial2x3.txt
3,,  
,,2
```

```trivial_3x3_solution.txt
010  
110
```

which represent the following board

```ascii_board.txt
+--+--+--+  
|3 |##|  |  
|  |##|  |  
+--+--+--+  
|##|##|2 |  
|##|##|  |  
+--+--+--+
```

`tapa_solve.py` contains the resources to find solutions to the puzzle. It implements the "pilot" algorithm which gives preference to guess spots that fill the most cells after applying game rules, given by a deterministic engine.

`view_stats.py` makes simple exploratory data analysis from collected stats

The main board dataset was dumped from [Gridpuzzle](https://gridpuzzle.com/tapa) being the script used to dump available in `boards/gridpuzzle_script/dump.py`. New headers may be necessary to bypass anti-bot protection, they can be copied from the network tab of a browser's devtools.

HuggingFace dataset came from [here](https://github.com/filipeandersonn/Tapa-Dataset/blob/main/dados/boards.json).
