import { Component, type ReactNode } from "react";

import { ErrorState } from "@/components/common/states";

interface Props {
  children: ReactNode;
  /** Shown instead of the default message. */
  fallback?: ReactNode;
  /** Clears the error when this value changes (for example, the route). */
  resetKey?: string;
}

export class ErrorBoundary extends Component<Props, { error: Error | null }> {
  override state: { error: Error | null } = { error: null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  override componentDidUpdate(previous: Props) {
    if (this.state.error && previous.resetKey !== this.props.resetKey) this.setState({ error: null });
  }

  override render() {
    if (!this.state.error) return this.props.children;
    if (this.props.fallback !== undefined) return this.props.fallback;
    return (
      <ErrorState
        title="This page stopped working"
        error={new Error("An unexpected error occurred. Your saved interviews are not affected.")}
        onRetry={() => window.location.reload()}
        className="my-10"
      />
    );
  }
}
