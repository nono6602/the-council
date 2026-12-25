import type { ProviderStatus, SettingsResponse } from "../types";

export function isLocalProvider(provider: Pick<ProviderStatus, "id">): boolean {
  return provider.id === "demo" || provider.id === "manual";
}

export function isProviderConnected(provider: ProviderStatus): boolean {
  if (isLocalProvider(provider)) return true;
  return provider.configured && provider.status === "connected";
}

export function configuredRealProviders(settings: SettingsResponse | null): ProviderStatus[] {
  return (
    settings?.providers.filter(
      (provider) => !isLocalProvider(provider) && provider.configured,
    ) ?? []
  );
}

export function connectedRealProviders(settings: SettingsResponse | null): ProviderStatus[] {
  return configuredRealProviders(settings).filter(isProviderConnected);
}

export function connectedModelEndpoints(settings: SettingsResponse | null): Array<{
  provider: ProviderStatus;
  model: ProviderStatus["models"][number];
}> {
  return connectedRealProviders(settings).flatMap((provider) =>
    provider.models.map((model) => ({ provider, model })),
  );
}

export function providerStatusKey(provider: ProviderStatus): string {
  if (isLocalProvider(provider)) return "available_locally";
  if (!provider.configured || provider.status === "unconfigured" || provider.status === "not_configured") {
    return "unconfigured";
  }
  return provider.status;
}
