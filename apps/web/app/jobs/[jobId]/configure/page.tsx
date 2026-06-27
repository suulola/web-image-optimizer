import { ConfigurePage } from "@/components/ConfigurePage";

export default async function Page({
  params,
}: {
  params: Promise<{ jobId: string }>;
}) {
  const { jobId } = await params;
  return <ConfigurePage jobId={jobId} />;
}
