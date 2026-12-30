import logging
import pandas as pd

from floor_estimation import estimate_floors, CITY_GML_FOLDER, OBLIQUE_IMGS_FOLDER

logger = logging.getLogger(__name__)


# Runs the estimation for every building in the table and fills in est_normal and est_roof
def estimate_all(df, save_united_facades=False, save_united_roofs=False):
    # sorted for optimization,
    # so that buildings with the same photos come one after another
    ordered = df.sort_values(["territory", "group"])

    for i, (idx, row) in enumerate(ordered.iterrows(), start=1):
        model_file = CITY_GML_FOLDER + row["gml_file"]
        group_dir = OBLIQUE_IMGS_FOLDER + row["territory"] + "/" + row["group"]
        try:
            floors, roof_floors = estimate_floors(row["street_name"].strip(), model_file,
                                                  row["building_id"], group_dir,
                                                  save_united_facades=save_united_facades,
                                                  save_united_roofs=save_united_roofs)
        except Exception:
            logger.exception("%s: crashed", row["building_id"])
            floors, roof_floors = None, None

        df.loc[idx, "est_normal"] = floors
        df.loc[idx, "est_roof"] = roof_floors
        print(f"{i}/{len(df)}  {row['building_id']}  floors: {floors}  roof floors: {roof_floors}")


# Success rates for everything, each territory and each group, split by roof type
def make_stats(df):
    known = df.dropna(subset=["n_normal", "n_roof"])       
    normal_ok = known["est_normal"] == known["n_normal"]
    both_ok = normal_ok & (known["est_roof"] == known["n_roof"])

    areas = [("all", "all")]
    for territory in sorted(known["territory"].unique()):
        areas.append((territory, "all"))
        for group in sorted(known.loc[known["territory"] == territory, "group"].unique()):
            areas.append((territory, group))

    rows = []
    for territory, group in areas:
        for roof_type in ["all", *sorted(known["roof_type"].unique())]:
            mask = pd.Series(True, index=known.index)
            if territory != "all":
                mask &= known["territory"] == territory
            if group != "all":
                mask &= known["group"] == group
            if roof_type != "all":
                mask &= known["roof_type"] == roof_type
            if not mask.any():
                continue

            rows.append({
                "territory": territory,
                "group": group,
                "roof_type": roof_type,
                "buildings": mask.sum(),
                "no_estimate": known.loc[mask, "est_normal"].isna().sum(),
                "success_normal_%": round(100 * normal_ok[mask].mean(), 1),
                "success_normal_and_roof_%": round(100 * both_ok[mask].mean(), 1),
            })
    return pd.DataFrame(rows)



def run_bulk_test(csv_path, territory=None, group=None, first_n=None,
                  save_united_facades=False, save_united_roofs=False):
    df = pd.read_csv(csv_path)
    if territory is not None:
        df = df[df["territory"] == territory]
    if group is not None:
        df = df[df["group"] == group]
    df = df.iloc[:first_n].copy()                          

    if df.empty:
        print("No buildings match")
        return

    estimate_all(df, save_united_facades, save_united_roofs)
    stats = make_stats(df)

    whole_numbers = ["n_roof", "n_normal", "n_underground", "est_roof", "est_normal", "est_underground"]
    df[whole_numbers] = df[whole_numbers].astype("Int64")

    name = csv_path.removesuffix(".csv")
    df.to_csv(name + "_estimated.csv", index=False, encoding="utf-8-sig")
    stats.to_csv(name + "_stats.csv", index=False, encoding="utf-8-sig")
    print(stats.to_string(index=False))




# Entry
if __name__ == "__main__":
    logging.basicConfig(filename="bulk_testing.log", filemode="w", encoding="utf-8", level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    run_bulk_test("buildings.csv", save_united_facades=True, first_n=20, territory="uzemi02")