import Link from "next/link";

type Section = { eyebrow: string; title: string; body: string; bullets?: string[] };

const content: Record<string, { eyebrow: string; title: string; intro: string; sections: Section[] }> = {
  about: {
    eyebrow: "About Ellenor Events",
    title: "A calmer way to bring people and plans together.",
    intro: "Ellenor Events is built for the celebrations that carry meaning in Uganda: the church wedding, the introduction, the family gathering, the birthday and the moments that bring a community close.",
    sections: [
      { eyebrow: "Our approach", title: "Elegant in the details, practical in the work.", body: "We believe good planning should reduce noise, not add to it. Ellenor gives an event owner and their trusted team one clear place for the choices, people and responsibilities behind the day." },
      { eyebrow: "Made locally", title: "Grounded in the way celebrations happen here.", body: "From Kampala to Wakiso, we make space for different families, traditions and event types without forcing every celebration into the same template." },
      { eyebrow: "Our promise", title: "Elegant. Timeless. Intentional.", body: "Every part of the product is designed to help you make thoughtful decisions, share the right information and stay close to what matters." }
    ]
  },
  services: {
    eyebrow: "What Ellenor offers",
    title: "Planning tools and a helping hand.",
    intro: "Use the Ellenor digital workspace to plan at your own pace. If you prefer hands-on support, our professional wedding planning team can help too.",
    sections: [
      { eyebrow: "Plan", title: "A connected event workspace.", body: "Keep tasks, guests, budget, timeline, documents, meetings and event communications connected to the event they belong to.", bullets: ["Event overview and checklist", "Guests, invitations and RSVP tracking", "Budget and provider-linked costs", "Timeline, meetings and private documents"] },
      { eyebrow: "Discover", title: "Meet providers with something real to show.", body: "Browse published Ugandan providers, open their profiles, review services and packages, then start a conversation when you are ready.", bullets: ["Search by category and location", "View services, packages and sample work", "Request an enquiry or meeting", "Keep provider conversations connected to your event"] },
      { eyebrow: "Coordinate", title: "Share the right work with the right people.", body: "Invite a partner, committee member or family viewer with permissions that match their role. Your planning information stays private to the people involved." },
      { eyebrow: "Professional planning", title: "Full wedding planning", body: "Work with Ellenor Events on the vision, supplier decisions and planning details leading up to your celebration." },
      { eyebrow: "Professional planning", title: "Wedding day coordination", body: "Bring the schedule and supplier handovers together with dedicated coordination on the day." },
      { eyebrow: "Professional planning", title: "Planning consultations", body: "Discuss your plans and get practical guidance on the next steps, without committing to full planning." }
    ]
  },
  contact: {
    eyebrow: "Contact Ellenor Events",
    title: "We would be glad to hear from you.",
    intro: "For account help, product questions or professional event-service enquiries, send us a message and tell us how we can help.",
    sections: [
      { eyebrow: "Email", title: "ellenoreventsug@gmail.com", body: "For the quickest response, include the email connected to your Ellenor Events account and a short description of what you need." },
      { eyebrow: "Social", title: "Follow the work", body: "Find Ellenor Events on Instagram at @ellenorevents_ug and TikTok at @ellenorevents_ug. Social links will be added here once the official profile destinations are confirmed." },
      { eyebrow: "Need an account?", title: "Start with a private workspace.", body: "Create an account to begin planning an event, or sign in to return to your existing workspace." }
    ]
  },
  faq: {
    eyebrow: "Help & answers",
    title: "A few useful answers before you begin.",
    intro: "If you need help with an existing account, contact Ellenor Events and include the email you use to sign in.",
    sections: [
      { eyebrow: "Getting started", title: "Do I need a package to explore Ellenor?", body: "Ellenor is currently available in Early Access. You can create an account and begin exploring your event workspace without entering payment details." },
      { eyebrow: "Privacy", title: "Who can see my event?", body: "Your event data is available to your account and the people you invite with the relevant event permissions. Public visitors can only see information providers choose to publish." },
      { eyebrow: "Providers", title: "Can I contact a provider before creating an event?", body: "You can browse public provider profiles. Create or sign in to an account and select an event before sending a private enquiry or meeting request." }
    ]
  },
  terms: {
    eyebrow: "Terms",
    title: "Use Ellenor Events with care.",
    intro: "These plain-language notes describe the intended use of the current Early Access product. They do not replace formal legal terms where those are required.",
    sections: [
      { eyebrow: "Your information", title: "Keep your account details accurate.", body: "Use an email address you control and do not share your password. Keep guest and event information appropriate for the people who need to see it." },
      { eyebrow: "Provider listings", title: "Review providers thoughtfully.", body: "Vendor profiles and sample work are for discovery. Confirm availability, terms and pricing directly with a provider before making commitments." },
      { eyebrow: "Early Access", title: "The product is still growing.", body: "Features may evolve during Early Access. We will not describe a payment, email or external delivery as complete unless the relevant provider confirms it." }
    ]
  },
  privacy: {
    eyebrow: "Privacy",
    title: "Your planning space should feel private.",
    intro: "Ellenor Events uses account, event and provider information to operate the product and show only the public information that has been intentionally published.",
    sections: [
      { eyebrow: "Private data", title: "Event details stay scoped to your workspace.", body: "Guests, budgets, documents, communications and membership data are protected by authenticated access and event permissions." },
      { eyebrow: "Public data", title: "Providers choose what to publish.", body: "Published provider profiles, services, packages and portfolio images can be visible in the public vendor directory. Private provider and customer records remain protected." },
      { eyebrow: "Questions", title: "Ask us about your information.", body: "If you have a privacy question or need help with an account, email ellenoreventsug@gmail.com." }
    ]
  }
};

export function PublicInfoPage({ page }: { page: keyof typeof content }) {
  const data = content[page];
  return (
    <section className="publicInfoPage stack">
      <header className="publicInfoIntro"><p className="eyebrow">{data.eyebrow}</p><h1>{data.title}</h1><p>{data.intro}</p><div className="buttonRow"><Link className="primaryButton" href="/register">Start planning</Link><Link className="ghostButton" href="/vendor-marketplace">Explore providers</Link></div></header>
      <section className="publicInfoSections">
        {data.sections.map((section) => <article className="publicInfoSection" key={section.title}><p className="eyebrow">{section.eyebrow}</p><h2>{section.title}</h2><p>{section.body}</p>{section.bullets ? <ul>{section.bullets.map((bullet) => <li key={bullet}>{bullet}</li>)}</ul> : null}</article>)}
      </section>
      {page === "services" ? (
        <div className="buttonRow">
          <a className="secondaryButton" href="mailto:ellenoreventsug@gmail.com?subject=Wedding%20planning%20enquiry">Enquire about planning services</a>
          <a className="secondaryButton" href="mailto:ellenoreventsug@gmail.com">ellenoreventsug@gmail.com</a>
          <a className="secondaryButton" href="tel:+256774622827">+256 774 622 827</a>
        </div>
      ) : null}
    </section>
  );
}
