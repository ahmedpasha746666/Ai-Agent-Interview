import { Badge, type BadgeTone } from "@/components/ui/badge";

export function TagList({ items, tone, empty = "None listed" }: { items: string[]; tone?: BadgeTone; empty?: string }) {
  if (!items.length) return <p className="text-sm text-muted-foreground">{empty}</p>;
  return (
    <ul className="flex flex-wrap gap-2">
      {items.map((item) => (
        <li key={item}>
          <Badge tone={tone}>{item}</Badge>
        </li>
      ))}
    </ul>
  );
}
