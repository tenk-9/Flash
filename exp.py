import subprocess
from datetime import datetime
import os

datasets_qis = {
    "adult": [
        "sex",
        "age",
        "race",
        "marital-status",
        "education",
        "native-country",
        "workclass",
        "salary-class",
    ],
    "cup": ["AGE", "GENDER", "INCOME", "MINRAMNT", "NGIFTALL", "STATE", "ZIP"],
    "fars": ["iage", "ideathday", "ideathmon", "ihispanic", "iinjury", "irace", "isex"],
    "atus": [
        "Age",
        "Birthplace",
        "Citizenship status",
        "Labor force status",
        "Marital status",
        "Race",
        "Region",
        "Sex",
    ],
    "ihis": ["AGE", "MARSTAT", "PERNUM", "QUARTER", "RACEA", "REGION", "SEX", "YEAR"],
    "ACS13_ma_15": [
        "AGEP",
        "CIT",
        "COW",
        "DDRS",
        "DEAR",
        "DEYE",
        "DOUT",
        "DPHY",
        "DREM",
        "FER",
        "GCL",
        "HINS1",
        "HINS2",
        "HINS3",
        "HINS4",
    ],
    # "ACS13_ma_20": [
    #     "AGEP",
    #     "CIT",
    #     "COW",
    #     "DDRS",
    #     "DEAR",
    #     "DEYE",
    #     "DOUT",
    #     "DPHY",
    #     "DREM",
    #     "FER",
    #     "GCL",
    #     "HINS1",
    #     "HINS2",
    #     "HINS3",
    #     "HINS4",
    #     "HINS5",
    #     "HINS6",
    #     "HINS7",
    #     "MAR",
    #     "MARHD",
    # ],
    # "ACS13_ma_25": [
    #     "AGEP",
    #     "CIT",
    #     "COW",
    #     "DDRS",
    #     "DEAR",
    #     "DEYE",
    #     "DOUT",
    #     "DPHY",
    #     "DREM",
    #     "FER",
    #     "GCL",
    #     "HINS1",
    #     "HINS2",
    #     "HINS3",
    #     "HINS4",
    #     "HINS5",
    #     "HINS6",
    #     "HINS7",
    #     "MAR",
    #     "MARHD",
    #     "MARHM",
    #     "MARHW",
    #     "MIG",
    #     "MIL",
    #     "PINCP",
    # ],
    # "ACS13_ma_30": [
    #     "AGEP",
    #     "CIT",
    #     "COW",
    #     "DDRS",
    #     "DEAR",
    #     "DEYE",
    #     "DOUT",
    #     "DPHY",
    #     "DREM",
    #     "FER",
    #     "GCL",
    #     "HINS1",
    #     "HINS2",
    #     "HINS3",
    #     "HINS4",
    #     "HINS5",
    #     "HINS6",
    #     "HINS7",
    #     "MAR",
    #     "MARHD",
    #     "MARHM",
    #     "MARHW",
    #     "MIG",
    #     "MIL",
    #     "PINCP",
    #     "PWGTP",
    #     "RELP",
    #     "SCHG",
    #     "SCHL",
    #     "SEX",
    # ],
}


# k = [5, 10, 50]
k = [5]
iter = 1

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
output_dir = f"result/exp_{timestamp}"

print("Experiment: Flash")
processes = []
for dataset in datasets_qis.keys():
    print(f"Dataset: {dataset}")
    qis = datasets_qis[dataset]
    print(f"  QIs: {qis}")
    for ki in k:
        print(f"  k: {ki}")
        
        for it in range(iter):
            print(f"    Iteration: {it + 1}/{iter}")

            # ACS13の時はpostfixを外す
            if "ACS13_ma" in dataset:
                data_dir = "_".join(dataset.split("_")[:-1])
            else:
                data_dir = dataset

            out_dir = f"{output_dir}/{dataset}/{'_'.join(qis)}/k{ki}/iter{it + 1}"
            os.makedirs(out_dir, exist_ok=False)
            cmd = [
                "uv",
                "run",
                "python",
                "main.py",
                "--k",
                str(ki),
                "--dataset",
                data_dir,
                "--q_cols",
                *qis,
                # "--time_limit",
                # str(300),
                "--output",
                out_dir,
            ]
            std = open(f"{out_dir}/out.txt", "w")
            err = open(f"{out_dir}/err.txt", "w")
            process = subprocess.Popen(cmd, text=True, stdout=std, stderr=err)
            processes.append((process, out_dir, std, err))
        

while processes:
    for i, (process, out_dir, stdout_file, stderr_file) in enumerate(processes):
        retcode = process.poll()
        if retcode is not None:  # プロセスが終了した
            print(f"    Process finished for {out_dir} with return code {retcode}")
            stdout_file.close()
            stderr_file.close()
            processes.pop(i)
            break

