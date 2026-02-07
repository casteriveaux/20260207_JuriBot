import { Stack } from "@fluentui/react";
import React from "react";
import { Light as SyntaxHighlighter } from "react-syntax-highlighter";
import json from "react-syntax-highlighter/dist/esm/languages/hljs/json";
import { a11yLight } from "react-syntax-highlighter/dist/esm/styles/hljs";

import styles from "./AnalysisPanel.module.css";

import { Thoughts } from "../../api";
import { AgentPlan } from "./AgentPlan";
import { TokenUsageGraph } from "./TokenUsageGraph";

SyntaxHighlighter.registerLanguage("json", json);

interface Props {
    thoughts: Thoughts[];
    onCitationClicked?: (citationFilePath: string) => void;
}

// Helper to truncate URLs
function truncateImageUrl(val: string) {
    if (typeof val === "string" && val.startsWith("data:image/")) {
        return val.slice(0, 30) + "...";
    }
    return val;
}

// Avoid rendering binary/PDF or other non-displayable content as text
function isBinaryOrPdfContent(value: unknown): boolean {
    if (typeof value !== "string") return false;
    const s = value.trim();
    if (s.startsWith("%PDF")) return true;
    if (s.length < 500) return false;
    const nonPrintable = (s.match(/[\x00-\x08\x0B\x0C\x0E-\x1F]/g) || []).length;
    return nonPrintable / s.length > 0.01;
}

export const ThoughtProcess = ({ thoughts, onCitationClicked }: Props) => {
    const [effort, setEffort] = React.useState<string | undefined>();

    return (
        <ul className={styles.tList}>
            {thoughts.map((t, ind) => {
                const hasAgenticPlan = Array.isArray(t.props?.query_plan) && t.props.query_plan.length > 0;
                return (
                    <li className={styles.tListItem} key={ind}>
                        <div className={styles.tStep}>{t.title}</div>
                        <Stack horizontal tokens={{ childrenGap: 5 }} className={styles.tPropRow}>
                            {t.props &&
                                (Object.keys(t.props).filter(k => k !== "token_usage" && k !== "query_plan") || []).map((k: any) => (
                                    <span className={styles.tProp} key={k}>
                                        {k}: {truncateImageUrl(JSON.stringify(t.props?.[k]))}
                                    </span>
                                ))}
                            {hasAgenticPlan && effort && <span className={styles.tProp}>effort: {effort}</span>}
                        </Stack>
                        {t.props?.token_usage && !hasAgenticPlan && (
                            <TokenUsageGraph tokenUsage={t.props.token_usage} reasoningEffort={t.props.reasoning_effort} />
                        )}
                        {hasAgenticPlan && (
                            <AgentPlan
                                queryPlan={t.props?.query_plan ?? []}
                                onEffortExtracted={setEffort}
                                onCitationClicked={onCitationClicked}
                                results={Array.isArray(t.description) ? t.description : []}
                            />
                        )}
                        {Array.isArray(t.description) || (t.description !== null && typeof t.description === "object") ? (
                            (() => {
                                const jsonStr = JSON.stringify(t.description, (key, value) => truncateImageUrl(value), 2);
                                if (isBinaryOrPdfContent(jsonStr) || jsonStr.length > 50000) {
                                    return (
                                        <div className={styles.tCodeBlock}>Content not displayable (too large or binary).</div>
                                    );
                                }
                                return (
                                    <SyntaxHighlighter language="json" wrapLines wrapLongLines className={styles.tCodeBlock} style={a11yLight}>
                                        {jsonStr}
                                    </SyntaxHighlighter>
                                );
                            })()
                        ) : isBinaryOrPdfContent(t.description) ? (
                            <div className={styles.tCodeBlock}>Content not displayable (binary or unsupported format).</div>
                        ) : (
                            <div>{t.description}</div>
                        )}
                    </li>
                );
            })}
        </ul>
    );
};
