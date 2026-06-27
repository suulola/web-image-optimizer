import { ProcessingPage } from "@/components/ProcessingPage";

export default async function Page({
  params,
}: {
  params: Promise<{ jobId: string }>;
}) {
  const { jobId } = await params;
  return <ProcessingPage jobId={jobId} />;
}
