#!/usr/bin/env python3
"""Checks the numbers quoted in the paper against the result tables in eval/out/.

Each entry names the place in the paper, the value as printed there, and how the value is read
from the tables (one cell, or a short calculation on cells: a difference, a ratio, the smallest or
largest value over the eight databases). A value passes if it equals the table value after rounding
to the number of decimals printed. Tables 2 and 4 to 7 of the paper are written from three_groups.csv and
source_choice.csv by the build script and are not repeated here.

Run:  python check_numbers.py
"""
import csv
import sys
from math import sqrt
from pathlib import Path

OUT = Path(__file__).resolve().parent / "eval" / "out"
_cache = {}
DBS = ["ipwho_is", "ipinfo", "ip2location_lite", "ip_api", "dbip_lite", "geojs", "reallyfreegeoip", "maxmind_geolite2"]


def rows(name):
    if name not in _cache:
        with open(OUT / name, newline="", encoding="utf-8") as fh:
            _cache[name] = list(csv.DictReader(fh))
    return _cache[name]


def get(name, col, **flt):
    hit = [r for r in rows(name) if all(r.get(k, "") == v for k, v in flt.items())]
    if len(hit) != 1:
        raise LookupError(f"{name} {flt}: {len(hit)} rows")
    return float(hit[0][col])


def T(col, **flt):
    """One cell of three_groups.csv (State coding, all addresses unless variant_ref is given)."""
    flt.setdefault("variant_ref", "all")
    return get("three_groups.csv", col, coding="state", **flt)


def src(col, db, group="probes", registry="whois", **kw):
    return T(col, section="source", item=db, group=group, registry=registry, **kw)


def rev(col, db, group="probes", registry="whois", **kw):
    return T(col, section="reverse", item=db, group=group, registry=registry, **kw)


def agr(col, item, group="probes", variant="all eight", **kw):
    return T(col, section="agreement", item=item, group=group, variant=variant, **kw)


def typ(col, item, group="probes"):
    return T(col, section="type", item=item, group=group)


def over(fn):
    """Values of fn over the eight databases."""
    return [fn(db) for db in DBS]


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (c - h), 100 * (c + h)


def path(col, step, set_="offline three", group="probes", variant_ref="all"):
    return get("source_choice.csv", col, section="path", set=set_, step=step, group=group, variant_ref=variant_ref)


def subsets(col, k, registry="both", min_answers="3.0", group="probes"):
    return get("source_choice.csv", col, section="subsets", group=group, variant_ref="all", registry=registry,
               min_answers=min_answers, databases=str(k))


def pair(col, a="ipwho_is", b="ipinfo", group="probes", name="pair_distance.csv"):
    return get(name, col, group=group, a=a, b=b)


def thin(col, variant, group="probes"):
    return get("aggregation_thin.csv", col, group=group, variant=variant)


def listed(col, item, section="summary", group="probes", listed_="yes"):
    return get("listed_devices.csv", col, group=group, section=section, item=item, listed=listed_)


def rule(col, *datasets):
    return sum(get("reference_rule_counts.csv", col, dataset=d) for d in datasets)


PROBE_SETS = ("probes", "probes_holdout", "probes_mobile_ext", "probes_pool")
C = []          # (place, printed value, function returning the table value)


def add(place, printed, fn):
    C.append((place, printed, fn))


# ---------------------------------------------------------------- Abstract and Section 1
for g, n, nets in (("probes", 7677, 2712), ("anchors", 973, 730), ("schools", 2126, 98)):
    add(f"Abstract / Table 1: addresses, {g}", n, lambda g=g: T("n", section="base", item="addresses", group=g))
    add(f"Table 1: networks, {g}", nets, lambda g=g: T("networks", section="base", item="addresses", group=g))
add("Sec. 1: RIPE Atlas addresses", 8650, lambda: sum(T("n", section="base", item="addresses", group=g) for g in ("probes", "anchors")))
add("Abstract: errors not shown by a whois cross-check, lowest share", 42, lambda: 100 - max(over(lambda d: src("caught_pct", d))))
add("Abstract: the same, highest share", 60, lambda: 100 - min(over(lambda d: src("caught_pct", d))))
add("Abstract / Sec. 1 / Sec. 6: database wrong where it disagrees with whois, lowest", 9.8, lambda: min(over(lambda d: src("flag_error_pct", d))))
add("the same, highest", 35.7, lambda: max(over(lambda d: src("flag_error_pct", d))))
add("Abstract / Sec. 6: risk ratio, lowest", 22, lambda: min(over(lambda d: src("risk_ratio", d))))
add("the same, highest", 41, lambda: max(over(lambda d: src("risk_ratio", d))))
add("Abstract / Sec. 1 / Sec. 5: error rate where all sources agree, probes", 0.24, lambda: agr("error_pct", "all agree"))
for g, who, dele in (("probes", 96.8, 92.2), ("anchors", 91.2, 77.6), ("schools", None, 99.1)):
    if who is not None:
        add(f"Table 1: whois right, {g}", who, lambda g=g: T("hit_pct", section="registry", item="whois", group=g))
    add(f"Table 1: delegation right, {g}", dele, lambda g=g: T("hit_pct", section="registry", item="delegation", group=g))
for g, lo, hi in (("probes", 98.0, 99.3), ("anchors", 90.7, 99.7), ("schools", 99.9, 100.0)):
    reg = "delegation" if g == "schools" else "whois"
    add(f"Table 1 / Sec. 4: databases right, lowest, {g}", lo, lambda g=g, reg=reg: 100 - max(over(lambda d: src("error_pct", d, g, reg))))
    add(f"the same, highest, {g}", hi, lambda g=g, reg=reg: 100 - min(over(lambda d: src("error_pct", d, g, reg))))
add("Sec. 1 / Sec. 6: error rate lower under agreement with whois, smallest reduction", 38,
    lambda: min(over(lambda d: 100 * (1 - src("agree_error_pct", d) / src("error_pct", d)))))
add("the same, largest reduction", 56, lambda: max(over(lambda d: 100 * (1 - src("agree_error_pct", d) / src("error_pct", d)))))
add("Sec. 1 / Sec. 6: ipwho.is overall", 0.72, lambda: src("error_pct", "ipwho_is"))
add("Sec. 1 / Sec. 6: ipwho.is where whois agrees", 0.44, lambda: src("agree_error_pct", "ipwho_is"))
add("Sec. 1 / Sec. 6: MaxMind overall", 2.01, lambda: src("error_pct", "maxmind_geolite2"))
add("Sec. 1 / Sec. 6: MaxMind where whois agrees", 0.88, lambda: src("agree_error_pct", "maxmind_geolite2"))
add("Sec. 1 / Sec. 5: all sources agree, addresses", 7041, lambda: agr("n", "all agree"))
add("Sec. 1 / Sec. 5: all sources agree, share", 91.7, lambda: agr("share_pct", "all agree"))
add("Sec. 1 / Sec. 5: all sources agree, errors", 17, lambda: agr("errors", "all agree"))
add("Sec. 1 / Sec. 6: errors a whois cross-check draws attention to, lowest", 40, lambda: min(over(lambda d: src("caught_pct", d))))
add("the same, highest", 58, lambda: max(over(lambda d: src("caught_pct", d))))
add("Sec. 1 / Sec. 5: databases disagree, addresses", 202, lambda: agr("n", "databases disagree"))
add("Sec. 1 / Sec. 5: databases disagree, share", 2.6, lambda: agr("share_pct", "databases disagree"))
add("Sec. 1: strongest database wrong among them", 15, lambda: 100 * agr("err_ipwho_is", "databases disagree") / agr("n", "databases disagree"))
add("Sec. 1: weakest database wrong among them", 64, lambda: 100 * agr("err_maxmind_geolite2", "databases disagree") / agr("n", "databases disagree"))
add("Sec. 1 / Sec. 5: only the registry disagrees, addresses", 434, lambda: agr("n", "only registry differs"))
add("Sec. 1 / Sec. 5: only the registry disagrees, error rate", 1.84, lambda: agr("error_pct", "only registry differs"))
add("Sec. 1 / Sec. 5: same wrong country as whois, lowest, probes", 14.2, lambda: min(over(lambda d: rev("names_registry_country_pct", d))))
add("the same, highest, probes", 30.9, lambda: max(over(lambda d: rev("names_registry_country_pct", d))))
add("Sec. 1 / Sec. 5: the same, lowest, anchors (ipinfo.io)", 2.4, lambda: rev("names_registry_country_pct", "ipinfo", "anchors"))
add("the same, highest, anchors (MaxMind)", 59.5, lambda: rev("names_registry_country_pct", "maxmind_geolite2", "anchors"))
add("the same, anchors (geojs.io)", 59.5, lambda: rev("names_registry_country_pct", "geojs", "anchors"))
add("Sec. 1 / Sec. 5: aggregation wrong where whois is right, probes", 0.11, lambda: rev("wrong_where_registry_right_pct", "aggregation"))
add("the same, anchors", 0.11, lambda: rev("wrong_where_registry_right_pct", "aggregation", "anchors"))
add("Sec. 1 / Sec. 5: database wrong where whois is right, lowest, probes", 0.17, lambda: min(over(lambda d: rev("wrong_where_registry_right_pct", d))))
add("the same, highest, probes", 0.94, lambda: max(over(lambda d: rev("wrong_where_registry_right_pct", d))))
add("Sec. 1: the same, lowest, anchors", 0, lambda: min(over(lambda d: rev("wrong_where_registry_right_pct", d, "anchors"))))
add("the same, highest, anchors", 5.5, lambda: max(over(lambda d: rev("wrong_where_registry_right_pct", d, "anchors"))))
add("Sec. 1 / Sec. 4: whois right, access networks", 98.9, lambda: typ("whois_hit_pct", "access"))
add("Sec. 1 / Sec. 4: whois right, hosting networks", 88.2, lambda: typ("whois_hit_pct", "hosting"))

# ---------------------------------------------------------------- Section 3
add("Sec. 3: probes listed", 9979, lambda: rule("n", *PROBE_SETS))
add("Sec. 3: probes with a location set automatically", 2223, lambda: rule("auto_geoip", *PROBE_SETS))
add("Sec. 3: anchors listed", 1077, lambda: rule("n", "anchors"))
add("Sec. 3: anchors kept", 973, lambda: rule("keep", "anchors"))
add("Sec. 3: schools listed", 2127, lambda: rule("n", "giga"))
add("Sec. 3: schools kept", 2126, lambda: rule("keep", "giga"))
for g, miss, tot in (("probes", 148, 7677), ("anchors", 7, 973), ("schools", 239, 2126)):
    reg = "delegation" if g == "schools" else "whois"
    add(f"Sec. 3: reallyfreegeoip.org missing, {g}", miss, lambda g=g, reg=reg, tot=tot: tot - src("answers", "reallyfreegeoip", g, reg))
add("Sec. 3: databases of one line name different countries, probes", 44, lambda: T("line_members_disagree", section="base", item="addresses", group="probes"))
add("the same, share", 0.6, lambda: 100 * T("line_members_disagree", section="base", item="addresses", group="probes") / 7677)
add("the same, anchors", 59, lambda: T("line_members_disagree", section="base", item="addresses", group="anchors"))
add("the same, share", 6.1, lambda: 100 * T("line_members_disagree", section="base", item="addresses", group="anchors") / 973)
add("Sec. 3 / Sec. 4: access networks, probes", 3456, lambda: typ("n", "access"))
add("Sec. 3 / Sec. 4: hosting networks, probes", 254, lambda: typ("n", "hosting"))
add("Sec. 3 / Sec. 4: other or unclear, probes", 3967, lambda: typ("n", "mixed"))
add("Sec. 3 / Sec. 5: whois returns EU, probes", 11, lambda: T("no_state", section="registry", item="whois", group="probes"))
add("the same, anchors", 2, lambda: T("no_state", section="registry", item="whois", group="anchors"))
add("Sec. 3: whois right without these, probes", 97.0,
    lambda: 100 * T("hits", section="registry", item="whois", group="probes") / (7677 - T("no_state", section="registry", item="whois", group="probes")))
add("the same, anchors", 91.3,
    lambda: 100 * T("hits", section="registry", item="whois", group="anchors") / (973 - T("no_state", section="registry", item="whois", group="anchors")))
add("Sec. 3 / Sec. 5: databases disagree, one vote per data line", 184, lambda: T("n", section="agreement_line", item="databases disagree", group="probes"))
add("Sec. 3: all agree, one vote per data line", 7043, lambda: T("n", section="agreement_line", item="all agree", group="probes"))
add("the same, errors", 17, lambda: T("errors", section="agreement_line", item="all agree", group="probes"))
add("Sec. 3: only the registry disagrees, one vote per data line", 450, lambda: T("n", section="agreement_line", item="only registry differs", group="probes"))
add("the same, errors", 8, lambda: T("errors", section="agreement_line", item="only registry differs", group="probes"))
add("the same, error rate", 1.78, lambda: T("error_pct", section="agreement_line", item="only registry differs", group="probes"))
for g in ("probes", "anchors", "schools"):
    add(f"Sec. 3: ties of the aggregation, {g}", 0, lambda g=g: get("aggregation_fallback.csv", "ties", group=g))
for g, fb, pct_ in (("probes", 107, 1.4), ("anchors", 20, 2.1), ("schools", 47, 2.2)):
    add(f"Sec. 3: no coordinate within 50 km, {g}", fb, lambda g=g: get("aggregation_fallback.csv", "fallback", group=g))
    add("the same, share", pct_, lambda g=g: get("aggregation_fallback.csv", "fallback_pct", group=g))
add("Abstract / Sec. 3 / Sec. 4 / Sec. 9: flagged probes", 39, lambda: T("listed_in_group", section="base", item="addresses", group="probes"))
add("Sec. 3: flagged anchors", 7, lambda: T("listed_in_group", section="base", item="addresses", group="anchors"))

# ---------------------------------------------------------------- Section 4
add("Sec. 4: whois right, probes, addresses", 7433, lambda: T("hits", section="registry", item="whois", group="probes"))
add("Sec. 4: the same, interval, lower", 96.4, lambda: T("wilson_lo", section="registry", item="whois", group="probes"))
add("the same, upper", 97.2, lambda: T("wilson_hi", section="registry", item="whois", group="probes"))
add("Sec. 4 / Sec. 5: whois errors, anchors", 86, lambda: 973 - T("hits", section="registry", item="whois", group="anchors"))
for db, g, e in (("ipwho_is", "probes", 55), ("ipinfo", "probes", 57), ("maxmind_geolite2", "probes", 154), ("geojs", "probes", 131),
                 ("ipinfo", "anchors", 3), ("ipwho_is", "anchors", 22), ("ip2location_lite", "anchors", 22),
                 ("maxmind_geolite2", "anchors", 81), ("geojs", "anchors", 81), ("reallyfreegeoip", "anchors", 90)):
    add(f"Sec. 4: errors of {db}, {g}", e, lambda db=db, g=g: src("errors", db, g))
add("Sec. 4: most errors of a database, schools", 3, lambda: max(over(lambda d: src("errors", d, "schools", "delegation"))))
add("Sec. 4: anchors in hosting networks", 105, lambda: typ("n", "hosting", "anchors"))
add("Sec. 4: ipinfo.io on anchors, error rate", 0.3, lambda: src("error_pct", "ipinfo", "anchors"))
add("the same, interval, lower", 0.1, lambda: wilson(3, 973)[0])
add("the same, upper", 0.9, lambda: wilson(3, 973)[1])
add("Sec. 4: ipinfo.io on probes in hosting networks, errors", 9, lambda: typ("err_ipinfo", "hosting"))
add("the same, error rate", 3.5, lambda: 100 * typ("err_ipinfo", "hosting") / typ("n", "hosting"))
add("the same, interval, lower", 1.9, lambda: wilson(typ("err_ipinfo", "hosting"), typ("n", "hosting"))[0])
add("the same, upper", 6.6, lambda: wilson(typ("err_ipinfo", "hosting"), typ("n", "hosting"))[1])
add("Sec. 4: ipwho.is on the same addresses, errors", 9, lambda: typ("err_ipwho_is", "hosting"))
add("Sec. 4: networks of these nine errors", 5, lambda: typ("errnets_ipinfo", "hosting"))
add("Sec. 4: flagged among them", 2, lambda: typ("errlisted_ipinfo", "hosting"))
add("Sec. 4: flagged probes, share of all probes", 0.5, lambda: 100 * T("listed_in_group", section="base", item="addresses", group="probes") / 7677)
for db, sh, el, e in (("ipwho_is", 23.6, 13, 55), ("ipinfo", 22.8, 13, 57)):
    add(f"Sec. 4: share of the errors of {db} on flagged probes", sh, lambda db=db: listed("share_of_errors_on_listed_pct", db, "database", listed_="both"))
    add("the same, errors on flagged probes", el, lambda db=db: listed("errors_listed", db, "database", listed_="both"))
add("Sec. 4: ipwho.is without flagged probes, errors", 42, lambda: listed("errors_unlisted", "ipwho_is", "database", listed_="both"))
add("the same, error rate", 0.55, lambda: listed("pct_unlisted", "ipwho_is", "database", listed_="both"))
add("Sec. 4: errors under full agreement on flagged probes", 4, lambda: agr("errors", "all agree") - agr("errors", "all agree", variant_ref="no_listed"))
add("Sec. 4: full agreement without flagged probes, errors", 13, lambda: agr("errors", "all agree", variant_ref="no_listed"))
add("the same, addresses", 7016, lambda: agr("n", "all agree", variant_ref="no_listed"))
add("the same, error rate", 0.19, lambda: agr("error_pct", "all agree", variant_ref="no_listed"))
add("Sec. 4: only the registry disagrees, errors on flagged probes", 5,
    lambda: agr("errors", "only registry differs") - agr("errors", "only registry differs", variant_ref="no_listed"))
add("Sec. 4: the same without flagged probes, errors", 3, lambda: agr("errors", "only registry differs", variant_ref="no_listed"))
add("the same, addresses", 424, lambda: agr("n", "only registry differs", variant_ref="no_listed"))
add("the same, error rate", 0.71, lambda: agr("error_pct", "only registry differs", variant_ref="no_listed"))
add("Sec. 4: flagged probes, all eight agree with the reference", 26, lambda: listed("count", "none_contradicts"))
add("Sec. 4: flagged probes, all eight disagree", 10, lambda: listed("count", "all_contradict"))
add("the same, naming one alternative country", 9, lambda: listed("count", "all_contradict_one_state"))
add("Sec. 4: flagged probes, two to four databases disagree", 3,
    lambda: sum(listed("count", str(k), "wrong_count") for k in (2, 3, 4)))
add("Sec. 4: delegation right, access networks", 96.2, lambda: typ("delegation_hit_pct", "access"))
add("Sec. 4: delegation right, hosting networks", 75.2, lambda: typ("delegation_hit_pct", "hosting"))
add("Sec. 4: Starlink addresses", 87, lambda: typ("n", "starlink"))
add("Sec. 4: whois right, Starlink", 80.5, lambda: typ("whois_hit_pct", "starlink"))
add("Sec. 4: delegation right, Starlink", 32.2, lambda: typ("delegation_hit_pct", "starlink"))
add("Sec. 4: MaxMind errors in hosting networks", 24, lambda: typ("err_maxmind_geolite2", "hosting"))
add("Sec. 4: access networks, share", 45, lambda: typ("share_pct", "access"))
add("Sec. 4: hosting networks, share", 3.3, lambda: typ("share_pct", "hosting"))
add("Sec. 4: other or unclear, share", 51.7, lambda: typ("share_pct", "mixed"))
add("Sec. 4: other or unclear, PeeringDB transit", 1894, lambda: get("third_group.csv", "count", group="probes", section="peeringdb", item="nsp"))
add("Sec. 4: other or unclear, no PeeringDB entry", 1140, lambda: get("third_group.csv", "count", group="probes", section="peeringdb", item="unknown"))
add("Sec. 4: other or unclear, ASdb Internet service provider", 2716, lambda: get("third_group.csv", "count", group="probes", section="asdb", item="isp"))

# ---------------------------------------------------------------- Section 5
add("Sec. 5: whois errors, probes", 244, lambda: 7677 - T("hits", section="registry", item="whois", group="probes"))
add("Sec. 5: whois names a wrong country, probes", 233, lambda: T("wrong_state", section="registry", item="whois", group="probes"))
add("the same, anchors", 84, lambda: T("wrong_state", section="registry", item="whois", group="anchors"))
add("Sec. 5: same wrong country as the delegation file, lowest", 4.7, lambda: min(over(lambda d: rev("names_registry_country_pct", d, registry="delegation"))))
add("the same, highest", 18.5, lambda: max(over(lambda d: rev("names_registry_country_pct", d, registry="delegation"))))
add("Sec. 5: database wrong where whois names a wrong country, lowest", 18, lambda: 100 - max(over(lambda d: rev("names_reference_state_pct", d))))
add("the same, highest", 41, lambda: 100 - min(over(lambda d: rev("names_reference_state_pct", d))))
add("Sec. 5: ipwho.is and ipinfo.io, median distance of the coordinates, km", 2.2, lambda: pair("median_km"))
add("Sec. 3: MaxMind and reallyfreegeoip.org, median distance of the coordinates, anchors, km", 0.06, lambda: pair("median_km", "reallyfreegeoip", "maxmind_geolite2", "anchors"))
add("Sec. 5: MaxMind and reallyfreegeoip.org, the same, probes", 0.00, lambda: pair("median_km", "reallyfreegeoip", "maxmind_geolite2"))
add("Sec. 5 / Sec. 6: ipwho.is and ipinfo.io name different countries", 6, lambda: pair("differ"))
add("the same, share", 0.08, lambda: 100 * pair("differ") / pair("both_state"))
add("Sec. 5: the same place name", 52.2, lambda: pair("same_city_exact_pct"))
add("Sec. 5: both wrong if errors were independent", 0.41, lambda: pair("expected", name="pairwise_errors.csv"))
add("Sec. 5: both name the same wrong country", 53, lambda: pair("same_wrong_state"))
add("Sec. 5: among them, whois names it too", 32, lambda: pair("sw_whois"))
add("Sec. 5: among them, flagged probes", 13, lambda: pair("sw_listed"))
add("Sec. 5: errors of ipwho.is a cross-check with ipinfo.io leaves unseen", 96.4, lambda: pair("share_of_a_pct", name="pairwise_errors.csv"))
add("Sec. 5: only the registry disagrees, errors", 8, lambda: agr("errors", "only registry differs"))
add("the same, interval, lower", 0.94, lambda: agr("wilson_lo", "only registry differs"))
add("the same, upper", 3.59, lambda: agr("wilson_hi", "only registry differs"))
add("Sec. 5: anchors, all sources agree, share", 75.5, lambda: agr("share_pct", "all agree", "anchors"))
add("the same, addresses", 735, lambda: agr("n", "all agree", "anchors"))
add("the same, errors", 1, lambda: agr("errors", "all agree", "anchors"))
add("Sec. 5: anchors, only the registry disagrees, addresses", 112, lambda: agr("n", "only registry differs", "anchors"))
add("the same, errors", 0, lambda: agr("errors", "only registry differs", "anchors"))
add("Sec. 5: anchors, databases disagree, share", 12.9, lambda: agr("share_pct", "databases disagree", "anchors"))
add("the same, addresses", 126, lambda: agr("n", "databases disagree", "anchors"))
add("Sec. 5: anchors, databases disagree, one vote per data line", 98, lambda: T("n", section="agreement_line", item="databases disagree", group="anchors"))
for db, e, p in (("ipwho_is", 30, 14.9), ("ipinfo", 32, 15.8), ("maxmind_geolite2", 129, 63.9)):
    add(f"Sec. 5: {db} wrong where the databases disagree", e, lambda db=db: agr(f"err_{db}", "databases disagree"))
    add("the same, share", p, lambda db=db: 100 * agr(f"err_{db}", "databases disagree") / 202)
add("Sec. 5: no database names the reference country", 6, lambda: agr("none_right", "databases disagree"))
add("Sec. 5: majority of the databases wrong", 48, lambda: get("disputed_majority.csv", "count", group="probes", item="majority_wrong"))
add("the same, share", 23.8, lambda: get("disputed_majority.csv", "of_disputed_pct", group="probes", item="majority_wrong"))
add("Sec. 5: among them, majority follows whois and a minority names the reference", 28,
    lambda: get("disputed_majority.csv", "count", group="probes", item="majority_wrong_is_whois_reference_named"))
add("Sec. 5: aggregation wrong where the databases disagree", 35, lambda: agr("errors_agg", "databases disagree"))
add("the same, share", 17.3, lambda: 100 * agr("errors_agg", "databases disagree") / 202)
OTHERS = [d for d in DBS if d not in ("ipwho_is", "ipinfo")]
add("Sec. 5: the other six against the aggregation, smallest difference, points", 14.9, lambda: min(agr(f"diff_pp_{d}", "databases disagree") for d in OTHERS))
add("the same, largest difference", 46.5, lambda: max(agr(f"diff_pp_{d}", "databases disagree") for d in OTHERS))
add("Sec. 5: vote of the data lines wrong", 44, lambda: agr("errors_line", "databases disagree"))
add("the same against the aggregation, points", 4.5, lambda: agr("diff_pp_line_vote", "databases disagree"))
for lab, col, v in (("by address, lower", "diff_iid_lo_line_vote", 1.0), ("by address, upper", "diff_iid_hi_line_vote", 7.9),
                    ("by network, lower", "diff_asn_lo_line_vote", 2.0), ("by network, upper", "diff_asn_hi_line_vote", 7.5)):
    add(f"the same, interval {lab}", v, lambda col=col: agr(col, "databases disagree"))
add("Sec. 5: anchors, ipinfo.io wrong where the databases disagree", 2, lambda: agr("err_ipinfo", "databases disagree", "anchors"))
add("Sec. 5: anchors, aggregation wrong", 20, lambda: agr("errors_agg", "databases disagree", "anchors"))
add("Sec. 5: anchors, ipinfo.io right where the aggregation is wrong", 18, lambda: agr("agg_wrong_db_right_ipinfo", "databases disagree", "anchors"))
add("Sec. 5: anchors, the aggregation right where ipinfo.io is wrong", 0, lambda: agr("agg_right_db_wrong_ipinfo", "databases disagree", "anchors"))
add("Sec. 5: anchors, difference in points", 14.3, lambda: -agr("diff_pp_ipinfo", "databases disagree", "anchors"))
add("Sec. 5: anchors, ipwho.is wrong", 21, lambda: agr("err_ipwho_is", "databases disagree", "anchors"))
add("Sec. 5: anchors, IP2Location wrong", 21, lambda: agr("err_ip2location_lite", "databases disagree", "anchors"))

# ---------------------------------------------------------------- Section 6
add("Sec. 6: databases right where only the registry disagrees", 98.2, lambda: 100 - agr("error_pct", "only registry differs"))
add("Sec. 6: ipwho.is wrong where whois disagrees", 22, lambda: src("flag_errors", "ipwho_is"))
add("the same, addresses", 224, lambda: src("flag_n", "ipwho_is"))
add("Sec. 6: MaxMind wrong where whois disagrees", 89, lambda: src("flag_errors", "maxmind_geolite2"))
add("the same, addresses", 249, lambda: src("flag_n", "maxmind_geolite2"))
add("Sec. 6: whois disagrees, fewest addresses", 201, lambda: min(over(lambda d: src("flag_n", d))))
add("the same, most", 249, lambda: max(over(lambda d: src("flag_n", d))))
add("the same, lowest share", 2.6, lambda: min(over(lambda d: 100 * src("flag_n", d) / src("answers", d))))
add("the same, highest share", 3.2, lambda: max(over(lambda d: 100 * src("flag_n", d) / src("answers", d))))
add("Sec. 6: delegation file disagrees, fewest addresses", 497, lambda: min(over(lambda d: src("flag_n", d, registry="delegation"))))
add("the same, most", 581, lambda: max(over(lambda d: src("flag_n", d, registry="delegation"))))
add("Sec. 6: delegation file, lowest risk ratio", 5.7, lambda: min(over(lambda d: src("risk_ratio", d, registry="delegation"))))
add("the same, highest", 14.8, lambda: max(over(lambda d: src("risk_ratio", d, registry="delegation"))))
add("Sec. 6: without flagged probes, error rate lower by, smallest, points", 0.1,
    lambda: min(over(lambda d: src("error_pct", d) - src("error_pct", d, variant_ref="no_listed"))))
add("the same, largest", 0.2, lambda: max(over(lambda d: src("error_pct", d) - src("error_pct", d, variant_ref="no_listed"))))
add("Sec. 6: without flagged probes, lowest risk ratio", 19, lambda: min(over(lambda d: src("risk_ratio", d, variant_ref="no_listed"))))
add("the same, highest", 43, lambda: max(over(lambda d: src("risk_ratio", d, variant_ref="no_listed"))))
SIX = [d for d in DBS if d not in ("ipwho_is", "ipinfo")]
add("Sec. 6: anchors, six databases, lowest risk ratio", 6.3, lambda: min(src("risk_ratio", d, "anchors") for d in SIX))
add("the same, highest", 21.3, lambda: max(src("risk_ratio", d, "anchors") for d in SIX))
add("Sec. 6: anchors, ipinfo.io, risk ratio", 5.3, lambda: src("risk_ratio", "ipinfo", "anchors"))
add("Sec. 6: anchors, ipwho.is, risk ratio", 3.9, lambda: src("risk_ratio", "ipwho_is", "anchors"))
add("Sec. 6: errors of ipwho.is that ipinfo.io does not share", 2,
    lambda: pair("errors_a", name="pairwise_errors.csv") - pair("both_wrong", name="pairwise_errors.csv"))
add("Sec. 6: anchors, ipwho.is and ipinfo.io name different countries", 19, lambda: pair("differ", group="anchors"))
add("Sec. 6: anchors, errors of ipinfo.io among them", 0,
    lambda: pair("errors_b", group="anchors", name="pairwise_errors.csv") - pair("same_wrong_state", group="anchors", name="pairwise_errors.csv"))
add("Sec. 6 / Sec. 7: aggregation, errors, probes", 60, lambda: src("errors", "aggregation"))
add("Sec. 6: among them, whois agrees", 43, lambda: src("agree_errors", "aggregation"))
add("Sec. 6: errors of the aggregation a whois cross-check draws attention to", 28.3, lambda: src("caught_pct", "aggregation"))
add("Sec. 6 / Sec. 7: aggregation, error rate, probes", 0.78, lambda: src("error_pct", "aggregation"))
add("Sec. 6: aggregation where whois agrees", 0.58, lambda: src("agree_error_pct", "aggregation"))
add("Sec. 6: aggregation where whois disagrees", 8.1, lambda: src("flag_error_pct", "aggregation"))
add("the same, errors", 17, lambda: src("flag_errors", "aggregation"))
add("the same, addresses", 209, lambda: src("flag_n", "aggregation"))
add("Sec. 6: aggregation, negative predictive value where whois agrees", 99.4,
    lambda: get("cross_check_confusion.csv", "npv_pct", group="probes", variant_ref="all", registry="whois", item="aggregation"))
add("Sec. 6: aggregation right, whois disagrees", 192, lambda: src("flag_n", "aggregation") - src("flag_errors", "aggregation"))
add("the same, addresses for which the aggregation is right", 7617, lambda: src("answers", "aggregation") - src("errors", "aggregation"))
add("the same, share", 2.5,
    lambda: 100 * (src("flag_n", "aggregation") - src("flag_errors", "aggregation")) / (src("answers", "aggregation") - src("errors", "aggregation")))
add("Sec. 6: aggregation, specificity of a disagreement with whois", 97.5,
    lambda: get("cross_check_confusion.csv", "specificity_pct", group="probes", variant_ref="all", registry="whois", item="aggregation"))
add("Sec. 6: aggregation, risk ratio", 14.1, lambda: src("risk_ratio", "aggregation"))
add("Sec. 6: anchors, whois disagrees among the errors of the aggregation", 4, lambda: src("flag_errors", "aggregation", "anchors"))
add("Sec. 6 / Sec. 7: anchors, errors of the aggregation", 21, lambda: src("errors", "aggregation", "anchors"))
add("Sec. 6: anchors, aggregation, risk ratio", 3.0, lambda: src("risk_ratio", "aggregation", "anchors"))
add("Sec. 6: one database left out, most shared errors", 24,
    lambda: max(agr("errors", "all agree", variant=f"without {d}") for d in DBS))
for var, e, n, p in (("cumulative best-first 2", 24, 7053, 0.34), ("cumulative best-first 3", 42, 7076, 0.59), ("cumulative best-first 5", 49, 6970, 0.70)):
    add(f"Sec. 6: {var}, errors", e, lambda var=var: agr("errors", "all agree", variant=var))
    add("the same, addresses", n, lambda var=var: agr("n", "all agree", variant=var))
    add("the same, error rate", p, lambda var=var: agr("error_pct", "all agree", variant=var))
add("Sec. 6: weakest left out first, fewest errors", 17, lambda: min(agr("errors", "all agree", variant=f"cumulative worst-first {k}") for k in (2, 3, 4, 5)))
add("the same, most", 18, lambda: max(agr("errors", "all agree", variant=f"cumulative worst-first {k}") for k in (2, 3, 4, 5)))

# ---------------------------------------------------------------- Section 7
add("Sec. 7: IP2Location, error rate", 1.17, lambda: src("error_pct", "ip2location_lite"))
add("Sec. 7: majority of the three offline databases", 1.20, lambda: path("error_pct", "majority of the databases"))
add("Sec. 7: aggregation of the three", 1.35, lambda: path("error_pct", "aggregation"))
add("Sec. 7: errors of IP2Location", 90, lambda: src("errors", "ip2location_lite"))
add("Sec. 7: among them, where the three disagree", 42, lambda: src("errors", "ip2location_lite") - path("errors", "databases agree"))
add("Sec. 7: addresses on which the three disagree", 157, lambda: 7677 - path("n", "databases agree"))
add("the same, share", 2.0, lambda: 100 - path("cover_pct", "databases agree"))
add("Sec. 7: the three agree, error rate", 0.64, lambda: path("error_pct", "databases agree"))
add("Sec. 7: the three and the delegation file agree, addresses", 7080, lambda: path("n", "databases and delegation agree"))
add("the same, share", 92.2, lambda: path("cover_pct", "databases and delegation agree"))
add("the same, errors", 32, lambda: path("errors", "databases and delegation agree"))
add("the same, error rate", 0.45, lambda: path("error_pct", "databases and delegation agree"))
add("Sec. 7: anchors, the three agree, addresses", 880, lambda: path("n", "databases agree", group="anchors"))
add("the same, share", 90.4, lambda: path("cover_pct", "databases agree", group="anchors"))
add("the same, errors", 5, lambda: path("errors", "databases agree", group="anchors"))
add("Sec. 7: anchors, the three and the delegation file agree, share", 76.7, lambda: path("cover_pct", "databases and delegation agree", group="anchors"))
add("the same, errors", 5, lambda: path("errors", "databases and delegation agree", group="anchors"))
add("Sec. 7: whois disagrees among them, addresses", 18, lambda: path("rest_n", "databases, delegation and whois agree"))
add("the same, share", 0.25, lambda: 100 * path("rest_n", "databases, delegation and whois agree") / path("n", "databases and delegation agree"))
add("the same, errors", 4, lambda: path("rest_errors", "databases, delegation and whois agree"))
add("the same, share of the 32 errors", 12.5, lambda: 100 * path("rest_errors", "databases, delegation and whois agree") / path("errors", "databases and delegation agree"))
add("Sec. 7: all five sources agree, error rate", 0.40, lambda: path("error_pct", "databases, delegation and whois agree"))
add("Sec. 7: the three and whois agree, error rate", 0.47, lambda: path("error_pct", "databases and whois agree"))
add("the same, share of addresses", 96.1, lambda: path("cover_pct", "databases and whois agree"))
add("Sec. 7: whois disagrees with the three, errors", 13, lambda: path("rest_errors", "databases and whois agree"))
add("the same, addresses", 145, lambda: path("rest_n", "databases and whois agree"))
add("the same, error rate", 9.0, lambda: path("rest_error_pct", "databases and whois agree"))
add("Sec. 7: delegation file disagrees with the three, errors", 16, lambda: path("rest_errors", "databases and delegation agree"))
add("the same, addresses", 440, lambda: path("rest_n", "databases and delegation agree"))
add("the same, error rate", 3.6, lambda: path("rest_error_pct", "databases and delegation agree"))
add("Sec. 7: three databases and both registry levels, fewest shared errors", 16, lambda: subsets("errors_min", 3))
add("the same, most", 49, lambda: subsets("errors_max", 3))
add("Sec. 7: five databases, fewest", 17, lambda: subsets("errors_min", 5))
add("the same, most", 42, lambda: subsets("errors_max", 5))
add("Sec. 7: aggregation of ipwho.is, ipinfo.io and IP2Location, errors, probes", 57, lambda: thin("errors_alike", "cumulative worst-first 5"))
add("the same, error rate", 0.74, lambda: 100 * thin("errors_alike", "cumulative worst-first 5") / 7677)
add("Sec. 7: aggregation of the MaxMind line, errors, probes", 137, lambda: thin("errors_alike", "cumulative best-first 5"))
add("the same, error rate", 1.78, lambda: 100 * thin("errors_alike", "cumulative best-first 5") / 7677)
add("Sec. 7: the same on anchors, strongest three", 9, lambda: thin("errors_alike", "cumulative worst-first 5", "anchors"))
add("the same, error rate", 0.92, lambda: 100 * thin("errors_alike", "cumulative worst-first 5", "anchors") / 973)
add("Sec. 7: the same on anchors, MaxMind line", 81, lambda: thin("errors_alike", "cumulative best-first 5", "anchors"))
add("the same, error rate", 8.32, lambda: 100 * thin("errors_alike", "cumulative best-first 5", "anchors") / 973)
add("Sec. 7: aggregation of all eight, anchors, error rate", 2.16, lambda: src("error_pct", "aggregation", "anchors"))
add("Sec. 7: delegation country differs two years back, probes", 2.0, lambda: T("changed_pct", section="drift", item="2y", group="probes"))
add("Sec. 7: the same ten years back", 16.5, lambda: T("changed_pct", section="drift", item="10y", group="probes"))
add("Sec. 7: registered in another country ten years back", 8.4, lambda: T("changed_allocated_pct", section="drift", item="10y", group="probes"))
add("Sec. 7: not yet allocated ten years back", 8.0, lambda: T("unallocated_pct", section="drift", item="10y", group="probes"))

# ---------------------------------------------------------------- Sections 8 and 9
add("Sec. 8: reallyfreegeoip.org missing, largest share (schools)", 11.2, lambda: 100 * (2126 - src("answers", "reallyfreegeoip", "schools", "delegation")) / 2126)
add("Sec. 9: database and whois agree, lowest share of addresses", 97, lambda: min(over(lambda d: 100 * src("agree_n", d) / src("answers", d))))
add("the same, highest", 97, lambda: max(over(lambda d: 100 * src("agree_n", d) / src("answers", d))))
add("Sec. 9: all sources agree, one wrong address in", 400, lambda: round(100 / agr("error_pct", "all agree"), -2))


# ---------------------------------------------------------------- Section 8: IPv6 on the same devices
def v6(col, item, group="probes", part="hit_rate", subset="all"):
    return get("ipv6_country.csv", col, group=group, part=part, subset=subset, item=item)


add("Sec. 8: probes with an IPv6 address evaluated", 2174, lambda: v6("n", "evaluated", part="counts", subset=""))
add("Sec. 8: anchors with an IPv6 address evaluated", 894, lambda: v6("n", "evaluated", group="anchors", part="counts", subset=""))
add("Sec. 8: majority of the three offline databases, IPv6, probes", 98.1, lambda: v6("v6_hit_pct", "vote3"))
add("the same, IPv4", 98.6, lambda: v6("v4_hit_pct", "vote3"))
add("Sec. 8: MaxMind on anchors, IPv6 below IPv4, percentage points", 4.4, lambda: -v6("delta_pp", "maxmind", group="anchors"))


# ---------------------------------------------------------------- Section 8: round-trip times on anchors
def lat(col, item, speed="fibre"):
    return get("anchor_latency_sources.csv", col, speed=speed, item=item)


add("Sec. 8: anchors with mesh measurements", 958, lambda: lat("measurable", "all anchors"))
add("Sec. 8: among them, reference country excluded", 1, lambda: lat("reference_excluded", "all anchors"))
add("Sec. 8: measurable errors of the aggregation on anchors", 20, lambda: lat("measurable", "aggregation"))
add("the same, country named by the aggregation excluded", 13, lambda: lat("source_excluded", "aggregation"))
add("the same, reference country excluded", 1, lambda: lat("reference_excluded", "aggregation"))


# ---------------------------------------------------------------- Section 8: location confirmed by the host after a dispute
def res(item, group="probes"):
    return get("resolved_tag.csv", "count", group=group, section="devices", item=item)


add("Sec. 8: probes whose host confirmed the location after a dispute", 8, lambda: res("tagged"))
add("the same, anchors", 7, lambda: res("tagged", "anchors"))
add("Sec. 8: among these probes, at least one database names another country", 3, lambda: res("tagged_any_database_wrong"))
add("the same, anchors", 1, lambda: res("tagged_any_database_wrong", "anchors"))
add("Sec. 8: errors on which all sources agree, among these probes", 0, lambda: res("tagged_full_agreement_wrong"))
add("the same, anchors", 0, lambda: res("tagged_full_agreement_wrong", "anchors"))


def decimals(x):
    s = repr(x) if isinstance(x, float) else str(x)
    return len(s.split(".")[1]) if "." in s else 0


def main():
    bad = 0
    for place, printed, fn in C:
        try:
            val = fn()
        except Exception as e:                      # noqa: BLE001  (a missing row is a failed check)
            print(f"FAIL  {place}: {type(e).__name__}: {e}")
            bad += 1
            continue
        d = decimals(printed)
        if round(val + 1e-9, d) != round(float(printed), d):
            print(f"FAIL  {place}: paper {printed}, tables {val:.4f}")
            bad += 1
    print(f"{len(C) - bad} of {len(C)} numbers match the tables.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
