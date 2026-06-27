import { useId, useMemo, useRef, useState, type KeyboardEvent } from "react";

import { useCodePreview } from "@/hooks/useResultsJob";
import type { CodePreviewInput, PublicManifest } from "@/lib/api";
import { codeTabs, initialCodeInput, type CodeTabKey } from "@/lib/results";

type CodeSectionProps = {
  jobId: string;
  manifest: PublicManifest;
};

export function CodeSection({ jobId, manifest }: CodeSectionProps) {
  const [codeInput, setCodeInput] = useState(() => initialCodeInput(manifest));
  const [activeTab, setActiveTab] = useState<CodeTabKey>("html");
  const { code, codeError, isCodeLoading } = useCodePreview(jobId, codeInput);
  const tabs = useMemo(() => codeTabs(code), [code]);
  const enabledTabs = tabs.filter((tab) => !tab.disabled);
  const selectedTab =
    tabs.find((tab) => tab.key === activeTab && !tab.disabled) ||
    enabledTabs[0] ||
    tabs[0];
  const tabRefs = useRef<Record<CodeTabKey, HTMLButtonElement | null>>({
    html: null,
    react: null,
    nextjs: null,
    tailwind: null,
  });

  function chooseTab(nextTab: CodeTabKey) {
    setActiveTab(nextTab);
    window.requestAnimationFrame(() => tabRefs.current[nextTab]?.focus());
  }

  function handleTabKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const index = enabledTabs.findIndex((tab) => tab.key === selectedTab.key);
    if (index < 0) {
      return;
    }
    if (event.key === "ArrowRight" || event.key === "ArrowDown") {
      event.preventDefault();
      chooseTab(enabledTabs[(index + 1) % enabledTabs.length].key);
    }
    if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
      event.preventDefault();
      chooseTab(
        enabledTabs[(index - 1 + enabledTabs.length) % enabledTabs.length].key,
      );
    }
    if (event.key === "Home") {
      event.preventDefault();
      chooseTab(enabledTabs[0].key);
    }
    if (event.key === "End") {
      event.preventDefault();
      chooseTab(enabledTabs[enabledTabs.length - 1].key);
    }
  }

  return (
    <section
      className="results-panel results-code"
      aria-labelledby="code-title"
    >
      <div className="results-section-header">
        <div>
          <p className="eyebrow">Implementation</p>
          <h2 id="code-title">Use these images on your website</h2>
        </div>
        {isCodeLoading ? <p>Updating snippets…</p> : null}
      </div>

      <CodePreferences values={codeInput} onChange={setCodeInput} />

      <p className="results-code-reminder">
        Confirm paths, alt text, and sizes against your project before using
        this code.
      </p>

      {codeError ? (
        <p className="results-inline-error" role="alert">
          Code snippets could not be updated. Check the values and try again.
        </p>
      ) : null}

      <div
        className="results-tablist"
        role="tablist"
        aria-label="Code examples"
        onKeyDown={handleTabKeyDown}
      >
        {tabs.map((tab) => (
          <button
            key={tab.key}
            ref={(node) => {
              tabRefs.current[tab.key] = node;
            }}
            type="button"
            role="tab"
            className="results-tab"
            id={`results-tab-${tab.key}`}
            aria-controls={`results-panel-${tab.key}`}
            aria-selected={selectedTab.key === tab.key}
            disabled={tab.disabled}
            tabIndex={selectedTab.key === tab.key ? 0 : -1}
            onClick={() => chooseTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {selectedTab ? (
        <CodePanel key={selectedTab.key} tab={selectedTab} />
      ) : null}
    </section>
  );
}

function CodePreferences({
  onChange,
  values,
}: {
  values: CodePreviewInput;
  onChange: (values: CodePreviewInput) => void;
}) {
  return (
    <div className="results-code-fields">
      <label>
        <span>Asset path</span>
        <input
          value={values.asset_path}
          onChange={(event) =>
            onChange({ ...values, asset_path: event.target.value })
          }
        />
      </label>
      <label>
        <span>Alt text</span>
        <input
          value={values.alt_text}
          disabled={values.decorative}
          onChange={(event) =>
            onChange({ ...values, alt_text: event.target.value })
          }
        />
      </label>
      <label>
        <span>`sizes` expression</span>
        <input
          value={values.sizes}
          onChange={(event) =>
            onChange({ ...values, sizes: event.target.value })
          }
        />
      </label>
      <label className="results-checkbox-row">
        <input
          type="checkbox"
          checked={values.decorative}
          onChange={(event) =>
            onChange({
              ...values,
              decorative: event.target.checked,
              alt_text: event.target.checked ? "" : values.alt_text,
            })
          }
        />
        <span>This image is decorative</span>
      </label>
    </div>
  );
}

function CodePanel({ tab }: { tab: ReturnType<typeof codeTabs>[number] }) {
  const panelId = useId();
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">(
    "idle",
  );

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(tab.code);
      setCopyState("copied");
      window.setTimeout(() => setCopyState("idle"), 1600);
    } catch {
      setCopyState("failed");
    }
  }

  return (
    <div
      role="tabpanel"
      id={`results-panel-${tab.key}`}
      aria-labelledby={`results-tab-${tab.key}`}
      className="results-code-panel"
    >
      <div className="results-code-panel-header">
        <div>
          <h3>{tab.label}</h3>
          <p>{tab.description}</p>
        </div>
        <button
          type="button"
          className="button-secondary px-4 py-2 text-sm"
          onClick={() => void copyCode()}
        >
          {copyState === "copied" ? "Copied" : "Copy code"}
        </button>
      </div>

      <p className="results-code-caveat">{tab.caveat}</p>
      <pre
        className="results-code-block"
        tabIndex={0}
        aria-describedby={panelId}
      >
        <code>{tab.code}</code>
      </pre>
      <p id={panelId} className="sr-only">
        Code block is horizontally scrollable and selectable.
      </p>
      <span className="sr-only" aria-live="polite" aria-atomic="true">
        {copyState === "copied" ? "Code copied" : ""}
      </span>
      {copyState === "failed" ? (
        <p className="results-inline-error" role="alert">
          Clipboard access failed. Select the code manually and copy it.
        </p>
      ) : null}
    </div>
  );
}
