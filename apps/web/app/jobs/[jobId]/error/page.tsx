import { JobErrorPage } from "@/components/JobErrorPage";

export default async function Page({
  params,
}: {
  params: Promise<{ jobId: string }>;
}) {
  const { jobId } = await params;
  return <JobErrorPage jobId={jobId} />;
}
