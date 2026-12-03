"""Roll out an immutable release to an already provisioned Milestone 6 environment."""

import argparse
import json
import re
import time
from urllib.request import urlopen

import boto3

ACCOUNT = "935087864170"
REGION = "us-east-1"


def smoke(url):
    for attempt in range(6):
        try:
            with urlopen(url, timeout=8) as response:
                if response.status == 200 and json.load(response)["status"] == "ok":
                    return
        except (OSError, ValueError, KeyError):
            pass
        if attempt < 5:
            time.sleep(5)
    raise RuntimeError(f"Health check failed at {url}")


def deploy_api(session, prefix, image, domain):
    client = session.client("lambda")
    names = [f"{prefix}-{suffix}" for suffix in ("migrate", "ws", "ingest", "api")]
    old = {name: client.get_alias(FunctionName=name, Name="live") for name in names}
    versions = {}
    shifted = {}
    for name in names:
        latest = client.get_function(FunctionName=name)
        result = client.update_function_code(
            FunctionName=name, ImageUri=image, Publish=True,
            RevisionId=latest["Configuration"]["RevisionId"],
        )
        client.get_waiter("function_updated_v2").wait(FunctionName=name)
        versions[name] = result["Version"]
        client.get_waiter("published_version_active").wait(
            FunctionName=name, Qualifier=result["Version"]
        )
    # Only an operator-provisioned, separately privileged migrator can read the RDS master secret.
    response = client.invoke(FunctionName=names[0], Qualifier=versions[names[0]], Payload=b"{}")
    if response.get("FunctionError") or json.load(response["Payload"]) != {"migrated": True}:
        raise RuntimeError("Migration failed before alias cutover; inspect the migrator log")
    try:
        for name in names:
            moved = client.update_alias(
                FunctionName=name, Name="live", FunctionVersion=versions[name],
                RevisionId=old[name]["RevisionId"],
            )
            shifted[name] = moved["RevisionId"]
        smoke(f"https://api.{domain}/healthz")
    except Exception:
        for name, revision in reversed(shifted.items()):
            client.update_alias(
                FunctionName=name, Name="live", FunctionVersion=old[name]["FunctionVersion"],
                RevisionId=revision,
            )
        raise


def deploy_web(session, prefix, image, domain):
    ecs = session.client("ecs")
    cluster = prefix + "-web"
    service = "web"

    def current():
        return ecs.describe_services(cluster=cluster, services=[service])["services"][0]

    def wait(target):
        ecs.get_waiter("services_stable").wait(
            cluster=cluster, services=[service], WaiterConfig={"Delay": 15, "MaxAttempts": 60},
        )
        if current()["taskDefinition"] != target:
            raise RuntimeError("ECS deployment circuit breaker restored the previous revision")

    previous = current()["taskDefinition"]
    task = ecs.describe_task_definition(taskDefinition=previous)["taskDefinition"]
    accepted = ecs.meta.service_model.operation_model("RegisterTaskDefinition").input_shape.members
    definition = {k: v for k, v in task.items() if k in accepted}
    web = next(c for c in definition["containerDefinitions"] if c["name"] == "web")
    web["image"] = image
    target = ecs.register_task_definition(**definition)["taskDefinition"]["taskDefinitionArn"]
    ecs.update_service(cluster=cluster, service=service, taskDefinition=target)
    try:
        wait(target)
        smoke(f"https://{domain}/api/health")
    except Exception:
        if current()["taskDefinition"] == target:
            ecs.update_service(cluster=cluster, service=service, taskDefinition=previous)
            wait(previous)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=["api", "web"])
    parser.add_argument("environment", choices=["staging", "prod"])
    parser.add_argument("digest")
    parser.add_argument("domain")
    args = parser.parse_args()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", args.digest):
        parser.error("A pinned SHA-256 ECR image digest is required")
    if not re.fullmatch(r"[a-z0-9.-]+", args.domain):
        parser.error("Invalid DNS name")
    session = boto3.Session(region_name=REGION)
    if session.client("sts").get_caller_identity()["Account"] != ACCOUNT:
        raise RuntimeError("Expected the LibreKitchen member account")
    image = (
        f"{ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com/"
        f"librekitchen-{args.service}-{args.environment}@{args.digest}"
    )
    deploy = deploy_api if args.service == "api" else deploy_web
    deploy(session, "librekitchen-" + args.environment, image, args.domain)


if __name__ == "__main__":
    main()
