import { Compass } from "lucide-react";
import { Link } from "react-router";

import { AmbientBackground } from "@/components/common/ambient-background";
import { EmptyState } from "@/components/common/states";
import { Button } from "@/components/ui/button";

export default function NotFoundPage() {
  return (
    <main className="grid min-h-dvh place-items-center">
      <AmbientBackground />
      <EmptyState
        icon={Compass}
        title="Page not found"
        description="This address does not match any page. It may have moved, or the link may be incomplete."
        action={
          <Button asChild>
            <Link to="/app">Go to interviews</Link>
          </Button>
        }
      />
    </main>
  );
}
