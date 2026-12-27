"use client";

export function WorkspaceDataState({ failed = false }: { failed?: boolean }) {
  if (failed) {
    return (
      <section className="panel workspaceDataState" role="alert">
        <h2>We couldn’t load this workspace</h2>
        <p>Your information hasn’t been changed. Please try again.</p>
        <button className="secondaryButton" type="button" onClick={() => window.location.reload()}>Try again</button>
      </section>
    );
  }
  return (
    <section className="panel workspaceDataState" role="status" aria-live="polite" aria-busy="true">
      <span className="loadingIndicator" aria-hidden="true" />
      <div><h2>Loading your workspace</h2><p>Getting the latest event information.</p></div>
    </section>
  );
}
