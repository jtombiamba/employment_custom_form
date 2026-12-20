import { describe, expect, it, vi, beforeEach } from "vitest";
import {
  deriveAppName,
  deriveFeatures,
  deriveHomePath,
  normalizeFeatureMode,
} from "./runtimeConfig";

describe("normalizeFeatureMode", () => {
  it("accepts valid modes", () => {
    expect(normalizeFeatureMode("all")).toBe("all");
    expect(normalizeFeatureMode("forms")).toBe("forms");
    expect(normalizeFeatureMode("quests")).toBe("quests");
  });

  it("falls back to 'all' for unknown or missing values", () => {
    expect(normalizeFeatureMode("bogus")).toBe("all");
    expect(normalizeFeatureMode(undefined)).toBe("all");
    expect(normalizeFeatureMode(null)).toBe("all");
    expect(normalizeFeatureMode(42)).toBe("all");
  });
});

describe("deriveFeatures", () => {
  it("enables both features in 'all' mode", () => {
    expect(deriveFeatures("all")).toEqual({ forms: true, quests: true });
  });

  it("enables only forms in 'forms' mode", () => {
    expect(deriveFeatures("forms")).toEqual({ forms: true, quests: false });
  });

  it("enables only quests in 'quests' mode", () => {
    expect(deriveFeatures("quests")).toEqual({ forms: false, quests: true });
  });
});

describe("deriveAppName", () => {
  it("uses the quest branding only when quests is the sole feature", () => {
    expect(deriveAppName({ forms: false, quests: true })).toBe("Mes Quêtes d'Apprentissage");
  });

  it("keeps the form builder name otherwise", () => {
    expect(deriveAppName({ forms: true, quests: false })).toBe("Custom Form Builder");
    expect(deriveAppName({ forms: true, quests: true })).toBe("Custom Form Builder");
  });
});

describe("deriveHomePath", () => {
  it("lands quests-only on /quests", () => {
    expect(deriveHomePath({ forms: false, quests: true })).toBe("/quests");
  });

  it("lands forms-only and 'all' on /dashboard", () => {
    expect(deriveHomePath({ forms: true, quests: false })).toBe("/dashboard");
    expect(deriveHomePath({ forms: true, quests: true })).toBe("/dashboard");
  });
});

describe("getAppVersion", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("reads the version from the runtime-injected config", async () => {
    vi.stubGlobal("window", {
      __RUNTIME_CONFIG__: { API_BASE_URL: "/api", APP_VERSION: "v1.2.3" },
    });
    const { getAppVersion } = await import("./runtimeConfig");
    expect(getAppVersion()).toBe("v1.2.3");
    vi.unstubAllGlobals();
  });

  it("falls back to an empty string when no version is injected", async () => {
    vi.stubGlobal("window", undefined);
    const { getAppVersion } = await import("./runtimeConfig");
    expect(getAppVersion()).toBe("");
    vi.unstubAllGlobals();
  });
});

describe("getMaxChallengesPerQuest", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("defaults to 20 when nothing is configured", async () => {
    vi.stubGlobal("window", undefined);
    const { getMaxChallengesPerQuest } = await import("./runtimeConfig");
    expect(getMaxChallengesPerQuest()).toBe(20);
    vi.unstubAllGlobals();
  });

  it("reads an override from the runtime-injected config", async () => {
    vi.stubGlobal("window", {
      __RUNTIME_CONFIG__: { API_BASE_URL: "/api", MAX_CHALLENGES_PER_QUEST: 12 },
    });
    const { getMaxChallengesPerQuest } = await import("./runtimeConfig");
    expect(getMaxChallengesPerQuest()).toBe(12);
    vi.unstubAllGlobals();
  });
});
