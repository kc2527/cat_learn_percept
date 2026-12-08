import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import os

# data analysis for CP perceptual baseline task
dir_data = "../data/"

df_cp = []      # cp trials

for fd in os.listdir(dir_data):
    dir_data_fd = os.path.join(dir_data, fd)
    if os.path.isdir(dir_data_fd):
        for fs in os.listdir(dir_data_fd):
            f_full_path = os.path.join(dir_data_fd, fs)
            if os.path.isfile(f_full_path):
                df = pd.read_csv(f_full_path)
                df['f_name'] = fs

                # mislabelled participant 268 as 213, fixing that here
                if fs == '268--213_cp_probe_full_2026-03-25_12h59.04.035.csv':
                    df['subject'] = 268


