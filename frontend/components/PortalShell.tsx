import Link from "next/link";
import Image from "next/image";
import { AuthNav } from "./AuthNav";
import { SessionLifecycle } from "./SessionLifecycle";
import { WorkspaceSidebar } from "./WorkspaceSidebar";

export function PortalShell({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="shell">
      <SessionLifecycle />
      <header className="header">
        <div className="headerInner">
          <Link className="brand" href="/">
            <Image className="brandLogo" src="/assets/ellenor-events-logo-64.png" alt="" width={38} height={38} priority unoptimized />
            <span className="brandCopy"><strong>Ellenor Events</strong><small>Elegant. Timeless. Intentional.</small></span>
          </Link>
          <AuthNav />
        </div>
      </header>
      <div className="appFrame">
        <WorkspaceSidebar />
        <main className="main">{children}</main>
      </div>
      <footer className="siteFooter"><div><strong>Ellenor Events</strong><span>Elegant. Timeless. Intentional.</span></div><nav aria-label="Footer navigation"><Link href="/about">About</Link><Link href="/services">Services</Link><Link href="/vendor-marketplace">Marketplace</Link><Link href="/contact">Contact</Link><Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link></nav><span className="siteFooterCopyright">© Ellenor Events · Uganda</span></footer>
    </div>
  );
}
