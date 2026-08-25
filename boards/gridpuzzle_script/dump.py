import requests
from time import sleep
from random import gauss
from bs4 import BeautifulSoup
import re
import subprocess

N_PUZZLES = 10
FOLDER = "../gridpuzzle"

BASE_URL = "https://gridpuzzle.com/tapa/"
difficulties = ["easy", "medium", "hard"]
sizes = [6, 7, 8, 9, 10, 12]
addresses = [f"{diff}-{size}" for diff in difficulties for size in sizes]

headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:153.0) Gecko/20100101 Firefox/153.0',
        'Cookie': 'cf_clearance=hp0lJIPTq3LJk1ARn0Rk7z16BtDbl7ululTdg7okplA-1787697783-1.2.1.1-9UR6fWTDqjlO9oObcnT3rWua1Q9RH9ulsAQzzXN269y0rkC9DfLhgvnjp_1STO2L0lwgh6gn4ibXwKO02E6Vn6jO6.dD1lWr_9_N.mxbuSWxh.tIX1MkAe39ZJ8qq4IMx9Nrh2yuBqVafsLlBKCnK.J5n7sQoaVUfx_GhTr.DExo6OfCvCiK9NEm99Aojy9E15QyBwJqTqzw2kN9y9HvLvGSFyb0pUA2EHUXKlyfFZUk4N5wdTlO66godC1GppOZaqEdgvUaHftDIrGA.ZPAnVpBEOaaD2sLcIQhTY2rsyDYY0yZ4v6ttZj3xfa9IACyX52VBq2EYGSzh8v20hyaSffBCgqnKQrALkkSPpJyPmJpTGiV5ShuRNL9EA9Q3Nz4hMUci.FNoHdm8Ab8oZeBzahA4vOS2Bd.LngqV8fTTF3KRWyNeybLHGmU4TYBqUr2ZMizETGix2g46c0TLmAltg; g_state={"i_l":2,"i_ll":1787697789047,"i_b":"wnDKI43prrlJfFFMqd3ywuJvXhaMd+5aOyobKYIhJ+E","i_e":{"enable_itp_optimization":24},"i_et":1787697789047,"i_p":1787784196058}'
        }

if __name__ == "__main__":
    # useful regex
    get_id = re.compile(r"Puzzle ID: kx(\S+)</div>")

    for addr in addresses:
        for _ in range(N_PUZZLES):
            # get puzzle
            page = requests.get(BASE_URL+addr, headers=headers)
            page_html = page.text
            soup = BeautifulSoup(page_html, "html.parser")
            puzzle = soup.find(id="puzzle")
            puzzle_id = get_id.search(page_html).groups()[0]

            # prepare code for show_answer
            with open("tapa.js", "rt") as fp:
                tapa_js = fp.read()

            my_code = f"puzzle_html=`{puzzle}`;\n"
            my_code += """
const { JSDOM } = require("jsdom");
const { window } = new JSDOM(puzzle_html);
const { jQueryFactory } = require("jquery/factory");
const $ = jQueryFactory(window);
var store = require('store')
"""
            my_code += f"{tapa_js}\n"
            my_code += """
plz.show_answer();
console.log(window.document.getElementById('puzzle').innerHTML)
            """

            # call function in nodejs
            with open("show_answer.js", "wt") as fp:
                fp.write(my_code)
            node_res = subprocess.run(["node",
                                       "--localstorage-file", "storage.bin",
                                       "./show_answer.js"],
                                      capture_output=True)
            # print("---")
            # print(node_res.stdout.decode())
            # print("---")
            # print(node_res.stderr.decode())
            # print("---")

            # parse result and save to ascii format
            solution_html = BeautifulSoup(node_res.stdout.decode(),
                                          "html.parser")
            cells = solution_html.find_all("div", "cell")

            field = ""
            solution = ""
            NUM_LIN = int(addr.split('-')[1])
            NUM_COL = NUM_LIN
            for pos, cell in enumerate(cells):
                i, j = pos // NUM_COL, pos % NUM_COL

                if "num_cell" in cell["class"]:
                    field += cell.text
                if "black_cell" in cell["class"]:
                    solution += "1"
                else:
                    solution += "0"
                if j == NUM_COL-1:
                    solution += "\n"
                    field += "\n"
                else:
                    field += ","

            print(f"Saving puzzle {puzzle_id} of type {addr}")
            with open(f"{FOLDER}/{addr}/{puzzle_id}.txt", "wt") as fp:
                fp.write(field)
            with open(f"{FOLDER}/{addr}/{puzzle_id}_sol.txt", "wt") as fp:
                fp.write(solution)

            sleep(max(0, gauss(5, 2)))  # avoid bot detection
