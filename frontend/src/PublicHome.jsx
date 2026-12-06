import { useEffect, useState } from "react";
import { getPrizes } from "./api.js";

const STAGES = [
  {
    number: 1,
    title: "Stage 1 · Online exam",
    description: "Show what you know in an age-appropriate subject exam.",
  },
  {
    number: 2,
    title: "Stage 2 · Video pitch",
    description: "Share an idea and explain how it can help your community.",
  },
  {
    number: 3,
    title: "Stage 3 · Young Creators Studio",
    description: "Turn a creative idea into a product for review.",
  },
  {
    number: 4,
    title: "Stage 4 · Grand finale (details pending)",
    description:
      "Qualification requires a Stage 2 video approval and an approved Stage 3 product. Event details are still being confirmed.",
  },
];

const FAQS = [
  {
    question: "Who can take part?",
    answer:
      "The competition is open to students from Primary 3 through SS3. Choose the class and academic category that match your current school year when you register.",
  },
  {
    question: "Do I need a parent or guardian?",
    answer:
      "Yes. A parent or guardian must provide consent before a student account can be created.",
  },
  {
    question: "How do I move to the next stage?",
    answer:
      "Stage progress is recorded in your dashboard. Passing the Stage 1 exam advances you to Stage 2. An administrator qualifies Stage 3 from your video pitch. Grand-finale qualification is automatic after your video is qualified and at least one Stage 3 product is approved.",
  },
  {
    question: "Where can I see prizes and results?",
    answer:
      "Sign in to your student dashboard to see your exam status, notifications, unlocked prizes, and video review updates.",
  },
];

export default function PublicHome({ onNavigate }) {
  const [prizes, setPrizes] = useState([]);
  const [prizeError, setPrizeError] = useState("");

  useEffect(() => {
    let active = true;
    getPrizes()
      .then((data) => {
        if (active) setPrizes(Array.isArray(data) ? data : data?.results || []);
      })
      .catch((error) => {
        if (active) {
          setPrizeError(error.message || "Unable to load prize information.");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <section className="hero-section">
        <div className="hero-content">
          <span className="eyebrow">LEARN · CREATE · SHINE</span>
          <h1>
            Big ideas start <span>with you.</span>
          </h1>
          <p>
            BEARILLY Educational Competition gives young learners a place to
            test their knowledge, share ideas, and create solutions for their
            communities.
          </p>
          <div className="hero-actions">
            <button
              type="button"
              className="button button-gold button-large"
              onClick={() => onNavigate("register")}
            >
              Join the competition
            </button>
            <button
              type="button"
              className="button button-light button-large"
              onClick={() => onNavigate("login")}
            >
              Student login
            </button>
          </div>
          <p className="hero-note">
            <span>✓</span> For students from Primary 3 through SS3
          </p>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="hero-decoration decoration-one" />
          <div className="hero-decoration decoration-two" />
          <div className="hero-card">
            <div className="hero-card-icon">✦</div>
            <span>YOUR NEXT BIG STEP</span>
            <h2>
              BEARILLY
              <br />
              <span className="gold-text">YOUNG CREATORS</span>
            </h2>
            <div className="hero-card-line" />
            <p>KNOWLEDGE · IDEAS · IMPACT</p>
          </div>
        </div>
      </section>

      <section className="portal-home-section" id="stages">
        <div className="portal-section-heading">
          <span className="eyebrow">YOUR JOURNEY</span>
          <h2>Four stages. A world of possibility.</h2>
          <p>
            Follow your progress from your first exam to the final competition
            stage.
          </p>
        </div>
        <div className="portal-stage-cards">
          {STAGES.map((stage) => (
            <article className="portal-card" key={stage.number}>
              <span className="stage-number">{stage.number}</span>
              <h3>{stage.title}</h3>
              <p>{stage.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="portal-eligibility">
        <div>
          <span className="eyebrow">WHO CAN JOIN?</span>
          <h2>Primary 3 to SS3</h2>
          <p>
            Every student deserves a chance to learn and lead. Registration
            groups students by academic category so activities fit their class.
          </p>
        </div>
        <div className="eligibility-badges">
          <span>Primary</span>
          <span>Junior Secondary</span>
          <span>Senior Secondary</span>
        </div>
      </section>

      <section className="portal-home-section">
        <div className="portal-section-heading">
          <span className="eyebrow">REWARDS</span>
          <h2>Prizes to celebrate your progress</h2>
          <p>See available rewards in your dashboard as you unlock each stage.</p>
        </div>
        {prizeError && <div className="alert alert-error">{prizeError}</div>}
        {prizes.length ? (
          <div className="portal-card-grid">
            {prizes.map((prize) => (
              <article className="portal-card" key={prize.id}>
                <span className="prize-sparkle" aria-hidden="true">
                  ✦
                </span>
                <h3>{prize.title}</h3>
                <p>{prize.description || "A reward for your hard work."}</p>
                <small>For finishing Stage {prize.unlocked_at_stage}</small>
              </article>
            ))}
          </div>
        ) : (
          !prizeError && <p className="portal-muted">Loading prizes…</p>
        )}
      </section>

      <section className="portal-faq">
        <div className="portal-section-heading">
          <span className="eyebrow">NEED TO KNOW?</span>
          <h2>Frequently asked questions</h2>
        </div>
        <div className="portal-faq-list">
          {FAQS.map((item) => (
            <details key={item.question}>
              <summary>{item.question}</summary>
              <p>{item.answer}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="portal-contact">
        <div>
          <span className="eyebrow">WE’RE HERE TO HELP</span>
          <h2>Questions? Get in touch.</h2>
          <p>
            For help with registration, sign-in, or competition stages, email
            our support team:
          </p>
          <a href="mailto:debrightyz@gmail.com">debrightyz@gmail.com</a>
        </div>
        <div className="portal-socials" aria-label="Social media placeholders">
          <span title="LinkedIn">in</span>
          <span title="X">𝕏</span>
          <span title="Instagram">◎</span>
          <span title="Facebook">f</span>
          <small>Social links coming soon</small>
        </div>
      </section>
    </>
  );
}
