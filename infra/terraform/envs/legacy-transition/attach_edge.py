"""Switch only viewer-request handlers on the verified legacy distribution, with ETag locking."""

import argparse
import json
from pathlib import Path

import boto3

OWNERS = {
    "food": ("908244053445", "E1212T2DNLAIDQ", {"knownfood.org", "knowingfood.org"}),
    "kitchen": ("935087864170", "EBDQYN0XNW0TO", {"librekitchen.org"}),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("owner", choices=OWNERS)
    parser.add_argument("version", type=int)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    account, distribution, apices = OWNERS[args.owner]
    if boto3.client("sts").get_caller_identity()["Account"] != account or args.version < 1:
        raise ValueError("Check the account and immutable edge version")
    cf = boto3.client("cloudfront")
    current = cf.get_distribution_config(Id=distribution)
    config = current["DistributionConfig"]
    hosts = apices | {"www." + apex for apex in apices}
    if set(config["Aliases"]["Items"]) != hosts:
        raise ValueError("Distribution aliases have changed")
    arn = f"arn:aws:lambda:us-east-1:{account}:function:knowing-food-legacy-redirect:{args.version}"
    with args.backup.open("x") as output:
        json.dump({"DistributionConfig": config, "ETag": current["ETag"]}, output)
    behaviors = [config["DefaultCacheBehavior"], *config["CacheBehaviors"].get("Items", [])]
    for behavior in behaviors:
        for collection in ["FunctionAssociations", "LambdaFunctionAssociations"]:
            prior = behavior[collection].get("Items", [])
            entries = [item for item in prior if item["EventType"] != "viewer-request"]
            if collection == "LambdaFunctionAssociations":
                entries.append(
                    {"EventType": "viewer-request", "LambdaFunctionARN": arn, "IncludeBody": False}
                )
            behavior[collection] = {"Quantity": len(entries)}
            if entries:
                behavior[collection]["Items"] = entries
    print(
        f"{distribution}: {len(hosts)} hostnames, {len(behaviors)} viewer-request associations to {arn}"
    )
    if args.apply:
        print(
            cf.update_distribution(
                Id=distribution, IfMatch=current["ETag"], DistributionConfig=config
            )["Distribution"]["Status"]
        )


if __name__ == "__main__":
    main()
