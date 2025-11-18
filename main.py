import argparse
from datetime import datetime

from src import utils
from src.flash import Flash
from src.lattice import Lattice
from src.utils import vprint

# parse command line arguments
parser = argparse.ArgumentParser(description="Run Incognito with specified parameters.")
parser.add_argument(
    "--dataset",
    type=str,
    default="adult",
    help="Dataset to use (default: 'adult'). Supported dataset: adult, atus, cup, fars, ihis.",
)
parser.add_argument(
    "--k",
    type=int,
    default=10,
    help="k-anonymity parameter (default: 10)",
)
parser.add_argument(
    "--q_cols",
    type=str,
    nargs="+",
    default=[
        "workclass",
        "sex",
        "education",
        "marital-status",
        # "age",
        "native-country",
    ],
    help="List of quasi-identifier columns to generalize (e.g., 'workclass', 'education'). For use of unofficial hierarchy, put _ at the end of the column name (e.g., 'workclass_').",
)
parser.add_argument(
    "--verbose",
    action="store_true",
    help="Enable verbose output",
)
parser.add_argument(
    "--dropna",
    action="store_true",
    help="Drops records which includes NaN.",
)
parser.add_argument(
    "--size_limit",
    type=int,
    default=None,
    help="FOR DEBUG: Limit the size of the dataset to this number of records. If None, all records are used.",
)
parser.add_argument(
    "--output",
    type=str,
    default=None,
    help="Place to output result. If not specified, generates name from quasi-identifiers, k value, and timestamp.",
)

args = parser.parse_args()
utils.set_verbose(args.verbose)

# fetch dataset
vprint("Fetching dataset:", args.dataset)
dataset = utils.read_dataset(args.dataset)
vprint(f"Dataset fetched: {dataset.shape[0]} records.")

# limit dataset size if specified
if args.size_limit is not None:
    dataset = dataset.head(args.size_limit)
    vprint(f"Dataset limited into {dataset.shape[0]} records.")

# drop nan if specified
if args.dropna:
    vprint("Dropping records with NaN values...")
    dataset = utils.dropna(dataset)
    vprint(f"Records after dropping NaN: {dataset.shape[0]}")

# read hierarchies definition
vprint(f"Reading generalization hierarchies for {args.q_cols}...")
hierarchies_dir = f"Data/{args.dataset}/hierarchies"
hierarchies = utils.read_hierarchies_by_col_names(args.q_cols, hierarchies_dir)

# init generalization lattice
lattice = Lattice(hierarchies)

# Flash
print(f"Starting Flash... with k={args.k} and quasi-identifiers: {args.q_cols}")
flash = Flash(lattice, dataset, args.k)
flash.run()
flash.print_result()
if utils.VERBOSE:
    flash.verify_result()

# Generate output directory name if not specified
if args.output is None:
    # 準識別子をアンダースコア区切りで連結（'_'サフィックスは除去）
    q_cols_str = "_".join([col.rstrip("_") for col in args.q_cols])
    # 実行日時を追加
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"result/{args.dataset}_{q_cols_str}_k{args.k}_{timestamp}"
else:
    output_dir = args.output

# Save results
flash.save_result(output_dir)

# result here
result = flash.get_result()
vprint(result)
