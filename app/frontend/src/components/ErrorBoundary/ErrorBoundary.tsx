import { Component, type ReactNode } from "react";

import { text } from "@/config/text";

import { Banner } from "../Banner/Banner";
import { Button } from "../Button/Button";

interface ErrorBoundaryProps {
  children: ReactNode;
  /** Banner title, e.g. which part of the page failed. */
  title?: ReactNode;
  /** Changing this value clears the error (e.g. the route path). */
  resetKey?: unknown;
}

interface ErrorBoundaryState {
  error: Error | null;
  resetKey: unknown;
}

/**
 * Catches render errors (and failed lazy chunk loads) below it, so one broken
 * part shows an error banner with a retry instead of blanking the whole app.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null, resetKey: this.props.resetKey };

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { error };
  }

  static getDerivedStateFromProps(props: ErrorBoundaryProps, state: ErrorBoundaryState): Partial<ErrorBoundaryState> | null {
    return Object.is(props.resetKey, state.resetKey) ? null : { error: null, resetKey: props.resetKey };
  }

  private retry = () => this.setState({ error: null });

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <Banner tone="error" title={this.props.title ?? text.errors.render}>
        <p>{text.errors.renderHelp}</p>
        <Button variant="secondary" size="sm" onClick={this.retry}>
          {text.common.retry}
        </Button>
      </Banner>
    );
  }
}
