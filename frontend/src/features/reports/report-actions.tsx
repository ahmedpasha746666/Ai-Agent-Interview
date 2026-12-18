import { Download, FileJson2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { useDownloadReport } from "@/features/reports/queries";
import type { ReportFormat } from "@/services/report-service";
import { errorMessage } from "@/services/http";

export function ReportDownloads({ reportId, size = "md" }: { reportId: string; size?: "sm" | "md" }) {
  const download = useDownloadReport();
  const run = (format: ReportFormat) =>
    download.mutate(
      { reportId, format },
      {
        onSuccess: () => toast.success(`${format.toUpperCase()} report downloaded`),
        onError: (error) => toast.error("Download failed", { description: errorMessage(error) }),
      },
    );
  const busy = (format: ReportFormat) => download.isPending && download.variables.format === format;
  return (
    <div className="flex flex-wrap gap-2">
      <Button size={size} variant="secondary" disabled={download.isPending} loading={busy("pdf")} onClick={() => run("pdf")}>
        <Download /> PDF
      </Button>
      <Button size={size} variant="ghost" disabled={download.isPending} loading={busy("json")} onClick={() => run("json")}>
        <FileJson2 /> JSON
      </Button>
    </div>
  );
}
