#!/usr/bin/env python3
"""Mobile Data Pack Comparer - Day 58 (2026-12-03)
Practical everyday tool: compare mobile recharge packs (data, minutes,
validity) by real value - taka per GB, taka per minute and taka per day -
so you can pick the cheapest pack for what you actually need, instead
of guessing from the headline price.

Usage:
    python3 mobile-data-pack-comparer.py                  # interactive mode
    python3 mobile-data-pack-comparer.py --test           # self-test
    python3 mobile-data-pack-comparer.py --add "GP 10GB" 199 10 0 30
    python3 mobile-data-pack-comparer.py --list           # compare all packs
    python3 mobile-data-pack-comparer.py --best-data      # cheapest per GB
    python3 mobile-data-pack-comparer.py --best-minutes   # cheapest per minute
    python3 mobile-data-pack-comparer.py --need 8 100     # cheapest pack for 8 GB + 100 min
"""

import argparse
import json
import os
import sys

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "mobile_data_pack_data.json")


def cost_per_gb(pack):
    """Taka per GB, or None when the pack has no data."""
    if pack["data_gb"] <= 0:
        return None
    return pack["price"] / pack["data_gb"]


def cost_per_minute(pack):
    """Taka per minute, or None when the pack has no minutes."""
    if pack["minutes"] <= 0:
        return None
    return pack["price"] / pack["minutes"]


def cost_per_day(pack):
    """Taka per day of validity, or None when validity is missing."""
    if pack["validity_days"] <= 0:
        return None
    return pack["price"] / pack["validity_days"]


def load_data(path=DATA_FILE):
    if not os.path.exists(path):
        return {"packs": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_data(data, path=DATA_FILE):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def add_pack(data, name, price, data_gb, minutes, validity_days):
    """Add one pack. Numbers must be >= 0 and price / validity > 0."""
    if price <= 0:
        raise ValueError("dam 0 er beshi hote hobe")
    if validity_days <= 0:
        raise ValueError("meyad 0 din er beshi hote hobe")
    if data_gb < 0 or minutes < 0:
        raise ValueError("data ar minute 0 ba tar beshi hote hobe")
    if data_gb == 0 and minutes == 0:
        raise ValueError("ontoto data ba minute ekta thakte hobe")
    for pack in data["packs"]:
        if pack["name"].lower() == name.lower():
            raise ValueError(f"{name} agei add kora ache")
    data["packs"].append({
        "name": name,
        "price": float(price),
        "data_gb": float(data_gb),
        "minutes": int(minutes),
        "validity_days": int(validity_days),
    })
    return data


def best_by(packs, key_fn):
    """Cheapest pack by a per-unit key; skips packs where the key is None."""
    ranked = [(key_fn(p), p) for p in packs if key_fn(p) is not None]
    if not ranked:
        return None
    return min(ranked, key=lambda item: item[0])[1]


def cheapest_for_need(packs, need_gb, need_minutes):
    """Cheapest pack that covers both the data and minutes needed."""
    fitting = [p for p in packs
               if p["data_gb"] >= need_gb and p["minutes"] >= need_minutes]
    if not fitting:
        return None
    return min(fitting, key=lambda p: p["price"])


def show_list(data):
    packs = data["packs"]
    if not packs:
        print("\nKono pack add kora nei — age --add diye add koro.\n")
        return
    print("\n📱 Pack tulona (kom dam age)")
    print("   " + "-" * 64)
    for pack in sorted(packs, key=lambda p: p["price"]):
        per_gb = cost_per_gb(pack)
        per_min = cost_per_minute(pack)
        gb_text = f"{per_gb:.2f} tk/GB" if per_gb is not None else "data nei"
        min_text = f"{per_min:.2f} tk/min" if per_min is not None else "minute nei"
        print(f"   {pack['name']}: {pack['price']:.0f} tk, "
              f"{pack['data_gb']:g} GB, {pack['minutes']} min, "
              f"{pack['validity_days']} din | {gb_text}, {min_text}, "
              f"{cost_per_day(pack):.2f} tk/din")
    best_data = best_by(packs, cost_per_gb)
    best_min = best_by(packs, cost_per_minute)
    if best_data:
        print(f"\n   👉 Data er jonno sera: {best_data['name']} "
              f"({cost_per_gb(best_data):.2f} tk/GB)")
    if best_min:
        print(f"   👉 Minute er jonno sera: {best_min['name']} "
              f"({cost_per_minute(best_min):.2f} tk/min)")
    print()


def interactive(data):
    print("📱 Mobile Data Pack Comparer")
    while True:
        print("\n1. Pack add koro   2. Tulona dekho   3. Amar dorkar onujayi "
              "sera pack   4. Ber hoyo")
        choice = input("Ki korbe? (1-4): ").strip()
        if choice == "1":
            try:
                name = input("Pack er naam: ").strip()
                price = float(input("Dam (tk): "))
                data_gb = float(input("Data (GB, na thakle 0): "))
                minutes = int(input("Minute (na thakle 0): "))
                days = int(input("Meyad (din): "))
                add_pack(data, name, price, data_gb, minutes, days)
                save_data(data)
                print(f"✅ {name} add holo.")
            except ValueError as exc:
                print(f"❌ {exc}")
        elif choice == "2":
            show_list(data)
        elif choice == "3":
            try:
                need_gb = float(input("Koto GB dorkar? "))
                need_min = int(input("Koto minute dorkar? "))
            except ValueError:
                print("❌ Shonkha dao.")
                continue
            pack = cheapest_for_need(data["packs"], need_gb, need_min)
            if pack:
                print(f"✅ Sera pack: {pack['name']} — {pack['price']:.0f} tk, "
                      f"{pack['data_gb']:g} GB, {pack['minutes']} min, "
                      f"{pack['validity_days']} din")
            else:
                print("❌ Kono pack ei dorkar ta metate pare na — "
                      "aro boro pack add koro.")
        elif choice == "4":
            break
        else:
            print("1 theke 4 er moddhe dao.")


def run_tests():
    data = {"packs": []}
    add_pack(data, "Pack A", 199, 10, 0, 30)
    add_pack(data, "Pack B", 149, 5, 100, 30)
    add_pack(data, "Pack C", 99, 0, 200, 15)
    # per-GB: A 19.90, B 29.80 -> A wins; per-minute: B 1.49, C 0.50 -> C wins
    assert round(cost_per_gb(data["packs"][0]), 2) == 19.90
    assert cost_per_gb(data["packs"][2]) is None
    assert round(cost_per_minute(data["packs"][1]), 2) == 1.49
    assert cost_per_minute(data["packs"][0]) is None
    assert round(cost_per_day(data["packs"][0]), 2) == 6.63
    assert best_by(data["packs"], cost_per_gb)["name"] == "Pack A"
    assert best_by(data["packs"], cost_per_minute)["name"] == "Pack C"
    # need 8 GB + 50 min: only A has 10 GB but 0 min, B has 5 GB -> none fits
    assert cheapest_for_need(data["packs"], 8, 50) is None
    # need 5 GB + 100 min: B fits exactly and is cheapest fitting pack
    assert cheapest_for_need(data["packs"], 5, 100)["name"] == "Pack B"
    # need 0 GB + 100 min: B (149) beats C? C has 0 GB so it fails the GB
    # check only when need_gb > 0; with need 0 GB, C (99) is cheapest
    assert cheapest_for_need(data["packs"], 0, 100)["name"] == "Pack C"
    # bad inputs are errors
    for bad in [("X", 0, 5, 0, 30), ("X", 100, 5, 0, 0),
                ("X", 100, 0, 0, 30)]:
        try:
            add_pack({"packs": []}, *bad)
            raise AssertionError("bad pack should fail")
        except ValueError:
            pass
    try:
        add_pack(data, "pack a", 100, 1, 0, 7)
        raise AssertionError("duplicate should fail")
    except ValueError:
        pass
    print("✅ Sob test pass: Pack A 19.90 tk/GB sera data pack, "
          "Pack C 0.50 tk/min sera minute pack; 5 GB + 100 min er jonno Pack B")


def main():
    parser = argparse.ArgumentParser(description="Mobile Data Pack Comparer")
    parser.add_argument("--test", action="store_true", help="run self-tests")
    parser.add_argument("--add", nargs=5, default=None,
                        metavar=("NAME", "PRICE_TK", "DATA_GB", "MINUTES", "DAYS"),
                        help="pack add koro")
    parser.add_argument("--list", action="store_true", help="sob pack er tulona dekho")
    parser.add_argument("--best-data", action="store_true",
                        help="data er jonno sobcheye sosta pack")
    parser.add_argument("--best-minutes", action="store_true",
                        help="minute er jonno sobcheye sosta pack")
    parser.add_argument("--need", nargs=2, type=float, default=None,
                        metavar=("GB", "MINUTES"),
                        help="amar dorkar (GB ar minute) metay emon sobcheye sosta pack")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    data = load_data()
    if args.add:
        name, price, data_gb, minutes, days = args.add
        try:
            add_pack(data, name, float(price), float(data_gb),
                     int(float(minutes)), int(float(days)))
            save_data(data)
            print(f"✅ {name} add holo.")
        except ValueError as exc:
            print(f"❌ {exc}")
            sys.exit(1)
        return
    if args.best_data:
        pack = best_by(data["packs"], cost_per_gb)
        print(f"Data er jonno sera: {pack['name']} "
              f"({cost_per_gb(pack):.2f} tk/GB)" if pack
              else "Kono data pack nei.")
        return
    if args.best_minutes:
        pack = best_by(data["packs"], cost_per_minute)
        print(f"Minute er jonno sera: {pack['name']} "
              f"({cost_per_minute(pack):.2f} tk/min)" if pack
              else "Kono minute pack nei.")
        return
    if args.need:
        need_gb, need_min = args.need
        pack = cheapest_for_need(data["packs"], need_gb, need_min)
        if pack:
            print(f"Sera pack: {pack['name']} — {pack['price']:.0f} tk, "
                  f"{pack['data_gb']:g} GB, {pack['minutes']} min, "
                  f"{pack['validity_days']} din")
        else:
            print("Kono pack ei dorkar ta metate pare na.")
        return
    if args.list:
        show_list(data)
        return
    interactive(data)


if __name__ == "__main__":
    main()
