import "server-only";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

type Partner = { apiKey: string; menu: string[]; name?: string };
type Partners = Map<string, Partner>;
type FailureCode =
  | "RESERVATION_PARTNERS_INVALID_CONFIGURATION"
  | "RESERVATION_PARTNERS_UNAVAILABLE";

export class ReservationPartnersError extends Error {
  constructor(public readonly code: FailureCode) {
    // Do not retain the SDK error, ARN, secret value or JSON parser diagnostics.
    super("Guest reservation configuration is unavailable.");
    this.name = "ReservationPartnersError";
  }
}

const uuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const secretArn = /^arn:(?:aws|aws-[a-z-]+):secretsmanager:([a-z0-9-]+):\d{12}:secret:[A-Za-z0-9/_+=.@-]+$/;
const cacheTtlMs = 60_000;
let cache: { arn: string; expiresAt: number; partners: Partners } | undefined;
let pending: { arn: string; result: Promise<Partners> } | undefined;
let sdk: { region: string; client: SecretsManagerClient } | undefined;

function invalidConfiguration(): never {
  throw new ReservationPartnersError("RESERVATION_PARTNERS_INVALID_CONFIGURATION");
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parsePartners(text: string): Partners {
  if (Buffer.byteLength(text, "utf8") > 65_536) invalidConfiguration();
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    invalidConfiguration();
  }
  if (!record(value)) invalidConfiguration();
  const partners: Partners = new Map();
  for (const [twin, item] of Object.entries(value)) {
    if (!uuid.test(twin) || !record(item)) invalidConfiguration();
    if (
      typeof item.apiKey !== "string" ||
      !/^[\x21-\x7e]{1,4096}$/.test(item.apiKey) ||
      !Array.isArray(item.menu) ||
      item.menu.length > 1000 ||
      !item.menu.every((revision) => typeof revision === "string" && uuid.test(revision)) ||
      (item.name !== undefined && (typeof item.name !== "string" || item.name.length > 200))
    ) invalidConfiguration();
    const id = twin.toLowerCase();
    if (partners.has(id)) invalidConfiguration();
    partners.set(id, {
      apiKey: item.apiKey,
      menu: [...new Set((item.menu as string[]).map((revision) => revision.toLowerCase()))],
      ...(typeof item.name === "string" ? { name: item.name } : {}),
    });
  }
  return partners;
}

async function readSecret(arn: string, region: string): Promise<Partners> {
  try {
    if (!sdk || sdk.region !== region) {
      sdk?.client.destroy();
      // No explicit credentials: the SDK uses the web runtime's standard IAM identity.
      sdk = { region, client: new SecretsManagerClient({ region, maxAttempts: 2 }) };
    }
    const response = await sdk.client.send(
      new GetSecretValueCommand({ SecretId: arn, VersionStage: "AWSCURRENT" }),
      { abortSignal: AbortSignal.timeout(5000) },
    );
    if (typeof response.SecretString !== "string") invalidConfiguration();
    return parsePartners(response.SecretString);
  } catch (error) {
    if (error instanceof ReservationPartnersError) throw error;
    throw new ReservationPartnersError("RESERVATION_PARTNERS_UNAVAILABLE");
  }
}

async function configuredPartners(): Promise<Partners> {
  const arn = process.env.RESERVATION_PARTNERS_SECRET_ARN;
  if (!arn) return parsePartners(process.env.RESERVATION_PARTNERS_JSON || "{}");
  const match = secretArn.exec(arn);
  if (!match) invalidConfiguration();
  if (cache?.arn === arn && Date.now() < cache.expiresAt) return cache.partners;
  if (pending?.arn === arn) return pending.result;

  // Expired credentials are never served on refresh failure. Parallel requests
  // share one refresh; successful values expire after one minute for rotation.
  cache = undefined;
  const result: Promise<Partners> = readSecret(arn, match[1])
    .then((partners) => {
      if (pending?.result === result) {
        cache = { arn, partners, expiresAt: Date.now() + cacheTtlMs };
      }
      return partners;
    })
    .finally(() => {
      if (pending?.result === result) pending = undefined;
    });
  pending = { arn, result };
  return result;
}

export async function reservationPartner(twin: string): Promise<Partner | undefined> {
  if (typeof twin !== "string" || !uuid.test(twin)) return;
  const entry = (await configuredPartners()).get(twin.toLowerCase());
  // Callers cannot mutate the authorization data retained by the warm process.
  return entry ? { ...entry, menu: [...entry.menu] } : undefined;
}
