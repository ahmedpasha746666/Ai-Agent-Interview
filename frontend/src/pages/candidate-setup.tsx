import { ArrowRight, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";

import { AiWorking } from "@/components/common/ai-working";
import { FileDropzone } from "@/components/common/file-dropzone";
import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Field, Textarea } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useUploadCandidate } from "@/features/candidates/queries";
import { useSystemInfo } from "@/features/system/queries";
import { errorMessage } from "@/services/http";

const MIN_JD_CHARACTERS = 80;

export default function CandidateSetupPage() {
  const navigate = useNavigate();
  const limits = useSystemInfo().data?.limits;
  const extensions = limits?.document_extensions ?? [".pdf", ".docx", ".txt"];
  const maxMb = limits?.max_document_mb ?? 10;

  const [resume, setResume] = useState<File | null>(null);
  const [source, setSource] = useState<"text" | "file">("text");
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [jobText, setJobText] = useState("");
  const [percent, setPercent] = useState(0);
  const upload = useUploadCandidate();
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const length = jobText.trim().length;
  const ready = Boolean(resume) && (source === "file" ? Boolean(jobFile) : length >= MIN_JD_CHARACTERS);

  const submit = () => {
    if (!resume || !ready || upload.isPending) return;
    setPercent(0);
    upload.mutate(
      {
        resume,
        jobDescription: source === "file" ? jobFile : null,
        jobDescriptionText: source === "text" ? jobText : undefined,
        onUploadProgress: setPercent,
      },
      {
        onSuccess: (result) => {
          toast.success("Profile ready", { description: "Check the details, then set up your interview." });
          if (mounted.current) void navigate(`/app/candidates/${result.session_id}`);
        },
      },
    );
  };

  const header = (
    <PageHeader
      title="Add a resume"
      description="The agent reads your resume and the job description, then compares them."
      back={{ to: "/app/candidates", label: "Candidates" }}
    />
  );

  if (upload.isPending)
    return (
      <>
        {header}
        {percent < 100 ? (
          <Card className="py-12 text-center">
            <h2 role="status" className="mb-5 text-lg font-semibold">
              Uploading files
            </h2>
            <Progress value={percent} label="Upload progress" className="mx-auto max-w-sm" />
            <p className="mt-3 font-mono text-sm text-muted-foreground">{percent}%</p>
          </Card>
        ) : (
          <AiWorking
            title="Reading your documents"
            description="Extracting experience and skills, then matching them to the role. This often takes a minute or two. Keep this page open."
          />
        )}
      </>
    );

  return (
    <>
      {header}
      <LlmNotice />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Resume" description="Use a file with selectable text. Scanned images cannot be read." />
          <FileDropzone label="Resume file" file={resume} onChange={setResume} extensions={extensions} maxMb={maxMb} />
        </Card>
        <Card>
          <CardHeader title="Job description" description="The full posting gives the best questions." />
          <Tabs value={source} onValueChange={(value) => setSource(value as "text" | "file")}>
            <TabsList aria-label="Job description source">
              <TabsTrigger value="text">Paste text</TabsTrigger>
              <TabsTrigger value="file">Upload file</TabsTrigger>
            </TabsList>
            <TabsContent value="text" className="mt-4">
              <Field
                label="Job description text"
                hint={
                  length < MIN_JD_CHARACTERS
                    ? `Paste at least ${MIN_JD_CHARACTERS} characters (${length} so far).`
                    : `${length.toLocaleString()} characters`
                }
              >
                <Textarea
                  className="min-h-52"
                  value={jobText}
                  onChange={(event) => setJobText(event.target.value)}
                  placeholder="Paste the responsibilities and requirements here"
                />
              </Field>
            </TabsContent>
            <TabsContent value="file" className="mt-4">
              <FileDropzone
                label="Job description file"
                file={jobFile}
                onChange={setJobFile}
                extensions={extensions}
                maxMb={maxMb}
              />
            </TabsContent>
          </Tabs>
        </Card>
      </div>
      {upload.error && (
        <p role="alert" className="mt-5 rounded-xl border border-destructive/35 bg-destructive/10 p-4 text-sm">
          {errorMessage(upload.error)} Your files are still selected, so you can try again.
        </p>
      )}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <p className="max-w-lg text-xs text-muted-foreground">
          Files are stored on this server. Their text is sent to OpenAI to extract your profile and write questions.
        </p>
        <Button size="lg" disabled={!ready} onClick={submit}>
          <Sparkles /> Analyze documents <ArrowRight />
        </Button>
      </div>
    </>
  );
}
