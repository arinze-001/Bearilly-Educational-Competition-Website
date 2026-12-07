
import { useState } from "react";
import "./BearillyPurpose.css";

const objectives = [
  {
    number: "01",
    title: "Promote Learning",
    description:
      "Promote learning through educational competitions and online examinations.",
  },
  {
    number: "02",
    title: "Discover Talent",
    description:
      "Identify, encourage and nurture the unique abilities and talents of students.",
  },
  {
    number: "03",
    title: "Encourage Creativity",
    description:
      "Provide opportunities for students to develop and showcase creative projects.",
  },
  {
    number: "04",
    title: "Ensure Fair Assessment",
    description:
      "Maintain fair assessment, transparent judging and merit-based qualification.",
  },
  {
    number: "05",
    title: "Reward Achievement",
    description:
      "Recognise outstanding performance through prizes, certificates and awards.",
  },
  {
    number: "06",
    title: "Build Essential Skills",
    description:
      "Develop confidence, critical thinking, innovation and problem-solving skills.",
  },
  {
    number: "07",
    title: "Build a Supportive Community",
    description:
      "Connect students, parents, guardians, teachers and administrators.",
  },
  {
    number: "08",
    title: "Empower Young Creators",
    description:
      "Create opportunities for young innovators to showcase and sell their products.",
  },
];

const pillars = [
  {
    id: "vision",
    label: "OUR VISION",
    title: "Inspiring the Next Generation",
    description:
      "To become a leading platform that inspires young minds, discovers talents, and empowers the next generation of innovators, leaders and problem-solvers.",
  },
  {
    id: "mission",
    label: "OUR MISSION",
    title: "Creating Opportunities to Excel",
    description:
      "To provide an inclusive and engaging digital environment where students can learn, compete, demonstrate their abilities, develop creativity and receive recognition for their achievements.",
  },
  {
    id: "goal",
    label: "OUR GOAL",
    title: "Empowering Every Learner",
    description:
      "To empower students from Primary 3 to Senior Secondary 3 through educational competitions, creative opportunities, digital learning and meaningful recognition.",
  },
];

export default function BearillyPurpose() {
  const [expanded, setExpanded] = useState({
    vision: false,
    mission: false,
    goal: false,
    objectives: false,
  });

  const toggleSection = (section) => {
    setExpanded((previous) => ({
      ...previous,
      [section]: !previous[section],
    }));
  };

  return (
    <section className="bearilly-purpose">
      <div className="bearilly-purpose-heading">
        <span className="bearilly-purpose-eyebrow">
          THE BEARILLY FOUNDATION
        </span>
        <h2>Our Purpose</h2>
        <p>
          The vision, mission and goals that guide everything
          we do at BEARILLY.
        </p>
      </div>

      <div className="bearilly-purpose-pillars">
        {pillars.map((pillar) => (
          <article
            className={`bearilly-purpose-pillar ${
              expanded[pillar.id] ? "expanded" : ""
            }`}
            key={pillar.id}
          >
            <button
              type="button"
              className="bearilly-purpose-toggle"
              aria-expanded={expanded[pillar.id]}
              aria-controls={`purpose-${pillar.id}`}
              onClick={() => toggleSection(pillar.id)}
            >
              <span className="bearilly-purpose-label">
                {pillar.label}
              </span>
              <h3>{pillar.title}</h3>
              <span className="bearilly-toggle-hint">
                {expanded[pillar.id] ? "Close details" : "Click to explore"}
                <span className="bearilly-toggle-icon">
                  {expanded[pillar.id] ? "−" : "+"}
                </span>
              </span>
            </button>

            {expanded[pillar.id] && (
              <div
                className="bearilly-purpose-details"
                id={`purpose-${pillar.id}`}
              >
                <p>{pillar.description}</p>
              </div>
            )}
          </article>
        ))}
      </div>

      <div className="bearilly-objectives">
        <div className="bearilly-objectives-heading">
          <span className="bearilly-purpose-eyebrow">
            OUR COMMITMENT
          </span>
          <h3>Our Objectives</h3>
          <p>
            Eight commitments that shape the BEARILLY experience.
          </p>
        </div>

        <button
          type="button"
          className="bearilly-objectives-toggle"
          aria-expanded={expanded.objectives}
          aria-controls="bearilly-objectives-grid"
          onClick={() => toggleSection("objectives")}
        >
          <span>
            {expanded.objectives
              ? "Hide Our Objectives"
              : "Explore Our Eight Objectives"}
          </span>
          <span className="bearilly-toggle-icon">
            {expanded.objectives ? "−" : "+"}
          </span>
        </button>

        {expanded.objectives && (
          <div
            className="bearilly-objectives-grid"
            id="bearilly-objectives-grid"
          >
            {objectives.map((objective) => (
              <article
                className="bearilly-objective-card"
                key={objective.number}
              >
                <span className="bearilly-objective-number">
                  {objective.number}
                </span>
                <h4>{objective.title}</h4>
                <p>{objective.description}</p>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="bearilly-purpose-motto">
        <span>LEARN.</span>
        <span>COMPETE.</span>
        <span>CREATE.</span>
        <span>EXCEL.</span>
      </div>
    </section>
  );
}
