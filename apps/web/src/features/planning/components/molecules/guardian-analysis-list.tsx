export function GuardianAnalysisList({
  title,
  messages,
}: {
  title: string;
  messages: readonly string[];
}) {
  if (!messages.length) return null;
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold">{title}</h3>
      <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
        {messages.map((message, index) => (
          <li key={`${index}:${message}`}>{message}</li>
        ))}
      </ul>
    </div>
  );
}
