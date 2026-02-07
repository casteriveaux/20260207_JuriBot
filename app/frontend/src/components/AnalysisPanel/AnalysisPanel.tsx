import { useMsal } from "@azure/msal-react";
import { Pivot, PivotItem, Spinner, SpinnerSize } from "@fluentui/react";
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { ChatAppResponse, getHeaders } from "../../api";
import { getToken, useLogin } from "../../authConfig";
import { MarkdownViewer } from "../MarkdownViewer";
import { SupportingContent } from "../SupportingContent";
import styles from "./AnalysisPanel.module.css";
import { AnalysisPanelTabs } from "./AnalysisPanelTabs";
import { ThoughtProcess } from "./ThoughtProcess";

interface Props {
    className: string;
    activeTab: AnalysisPanelTabs;
    onActiveTabChanged: (tab: AnalysisPanelTabs) => void;
    activeCitation: string | undefined;
    citationHeight: string;
    answer: ChatAppResponse;
    onCitationClicked?: (citationFilePath: string) => void;
}

const pivotItemDisabledStyle = { disabled: true, style: { color: "grey" } };

export const AnalysisPanel = ({ answer, activeTab, activeCitation, citationHeight, className, onActiveTabChanged, onCitationClicked }: Props) => {
    const isDisabledThoughtProcessTab: boolean = !answer.context.thoughts;
    const dataPoints = answer.context.data_points;
    const hasSupportingContent = Boolean(
        dataPoints &&
            ((dataPoints.text && dataPoints.text.length > 0) ||
                (dataPoints.images && dataPoints.images.length > 0) ||
                (dataPoints.external_results_metadata && dataPoints.external_results_metadata.length > 0))
    );
    const isDisabledSupportingContentTab: boolean = !hasSupportingContent;
    const isDisabledCitationTab: boolean = !activeCitation;
    const [citation, setCitation] = useState("");
    const [citationLoading, setCitationLoading] = useState(false);
    const [citationError, setCitationError] = useState<string | null>(null);
    const [iframeLoaded, setIframeLoaded] = useState(false);

    const client = useLogin ? useMsal().instance : undefined;
    const { t } = useTranslation();

    const fetchCitation = useCallback(async () => {
        if (!activeCitation) return;
        setCitation("");
        setCitationError(null);
        setCitationLoading(true);
        setIframeLoaded(false);
        const token = client ? await getToken(client) : undefined;

        try {
            const originalHash = activeCitation.indexOf("#") >= 0 ? activeCitation.split("#")[1] : "";
            const urlWithoutHash = activeCitation.split("#")[0];
            const hdrs = await getHeaders(token);
            const response = await fetch(urlWithoutHash, { method: "GET", headers: hdrs });
            if (!response.ok) {
                throw new Error(response.statusText || "Failed to load document");
            }
            const blob = await response.blob();
            const citationObjectUrl = URL.createObjectURL(blob);
            setCitation(originalHash ? `${citationObjectUrl}#${originalHash}` : citationObjectUrl);
        } catch (err) {
            setCitationError(err instanceof Error ? err.message : String(err));
        } finally {
            setCitationLoading(false);
        }
    }, [activeCitation, client]);

    useEffect(() => {
        fetchCitation();
    }, [fetchCitation]);

    const renderFileViewer = () => {
        if (!activeCitation) {
            return null;
        }

        const fileExtension = activeCitation.split(".").pop()?.toLowerCase();
        const isIframeType = fileExtension !== "png" && fileExtension !== "jpg" && fileExtension !== "jpeg" && fileExtension !== "md";

        const showLoader =
            citationLoading || (isIframeType && citation && !citationError && !iframeLoaded);

        const loader = showLoader && (
            <div className={styles.citationLoader} aria-live="polite">
                <Spinner size={SpinnerSize.large} label={t("citation.downloading", "Loading document...")} />
            </div>
        );

        if (citationError) {
            return (
                <div className={styles.citationError}>
                    <p className={styles.citationErrorMessage}>{t("citation.loadError")}: {citationError}</p>
                </div>
            );
        }

        const content =
            fileExtension === "png" || fileExtension === "jpg" || fileExtension === "jpeg" ? (
                <img src={citation} className={styles.citationImg} alt="Citation" />
            ) : fileExtension === "md" ? (
                <MarkdownViewer src={activeCitation} />
            ) : (
                <iframe
                    title="Citation"
                    src={citation}
                    width="100%"
                    height={citationHeight}
                    onLoad={() => setIframeLoaded(true)}
                />
            );

        return (
            <div className={styles.citationViewerContainer}>
                {loader}
                {citation && content}
            </div>
        );
    };

    return (
        <div className={`${styles.pivotWrapper} ${className}`}>
            <Pivot
                selectedKey={activeTab}
                onLinkClick={pivotItem => pivotItem && onActiveTabChanged(pivotItem.props.itemKey! as AnalysisPanelTabs)}
            >
            <PivotItem
                itemKey={AnalysisPanelTabs.ThoughtProcessTab}
                headerText={t("headerTexts.thoughtProcess")}
                headerButtonProps={isDisabledThoughtProcessTab ? pivotItemDisabledStyle : undefined}
            >
                <ThoughtProcess thoughts={answer.context.thoughts || []} onCitationClicked={onCitationClicked} />
            </PivotItem>
            <PivotItem
                itemKey={AnalysisPanelTabs.SupportingContentTab}
                headerText={t("headerTexts.supportingContent")}
                headerButtonProps={isDisabledSupportingContentTab ? pivotItemDisabledStyle : undefined}
            >
                <SupportingContent supportingContent={answer.context.data_points} />
            </PivotItem>
            <PivotItem
                itemKey={AnalysisPanelTabs.CitationTab}
                headerText={t("headerTexts.citation")}
                headerButtonProps={isDisabledCitationTab ? pivotItemDisabledStyle : undefined}
            >
                {renderFileViewer()}
            </PivotItem>
            </Pivot>
        </div>
    );
};
