# BEARILLY UI/UX Handover

This handover describes the React portal as currently implemented. It is an
implementation reference for frontend work, not a separate Figma prototype or
final approval of competition rules. The competition owner should confirm the
Stage 4 event details and replace the marked placeholder before publishing them
as final.

## Brand and shared UI

- The site header and footer use the BEARILLY name and competition branding.
- The public header keeps the theme switch and sign-in actions visible; the
  hamburger navigation is reserved for signed-in accounts. The sticky header
  hides while scrolling down and reappears while scrolling up.
- The compact footer includes social icon links with `#` placeholder
  destinations.
- Page-specific actions use a shared action-row style; the branded site footer
  is rendered once by the application shell on every route.
- Shared `.button`, `.portal-card`, `.portal-status`, `.portal-form`, and
  `.portal-tabs` styles provide reusable controls and content surfaces.
- Light and dark themes are persisted per browser and use separate surface,
  text, and border colors to preserve readability.
- `App.css` contains homepage and global shell styling. `Portal.css` contains
  dashboard, form, exam, table, and product-catalogue styling.
- Responsive layouts use breakpoints at 900/600 px in `App.css` and
  850/600 px in `Portal.css`. Navigation, content grids, exam layout, admin
  columns, and tables adapt or scroll for narrower screens.

## Screens and interactions

### Public homepage

`PublicHome.jsx` presents BEARILLY branding, competition introduction,
Primary 3–SS3 eligibility, four stage cards, prizes from the API, FAQs, and
registration/login calls to action. The support email is
`debrightyz@gmail.com`; social destinations are placeholders.

Stage 4 is identified as the grand finale, with event format and schedule
clearly marked pending confirmation. The current qualification rule is
automatic: an admin must qualify a student's Stage 2 video for Stage 3, and at
least one of the student's Stage 3 products must be approved.

### Registration, login, and recovery

`App.jsx` contains student registration, student/admin login, password reset
request, and reset-link confirmation screens. Registration requires first and
last name, email, date of birth, school, class/category, favourite examination
subject, parent/guardian name and phone, password confirmation, and parent
consent. Parent email is optional. Registration continues to a separate email
verification screen with the resend option; the ordinary login form does not
show verification controls. The API validates required fields and matching
class/category.

### Student dashboard

`StudentDashboard.jsx` displays the competition ID, profile-picture settings,
stage tracker, exam results, prize centre, video-pitch status, creator-product
summary, support counts, no-payment request counts, notifications, and grand
finale qualification status. Refresh status to fetch updated account and
competition information.

### Examination

`Examinations.jsx` provides exam selection/status, countdown timer, question
navigation, answer selection, answered progress, submission confirmation,
auto-submit on timeout, and the final score/pass result.

### Stage 2 video pitch

`VideoSubmissions.jsx` supports an HTTPS link or video upload (up to 100 MB)
plus a written pitch summary. The page shows AI feedback and admin review
status and explains the current evaluation/privacy behavior.

### Stage 3 Young Creators Studio

`YoungCreatorsStudio.jsx` provides product templates, product submission,
approval status, the approved-products catalogue, and one-time community
support. A signed-in student can submit one purchase request for another
student's approved product. Requests are for follow-up only; the site does not
process payments or record completed sales. Request status is visible to the
student and administrators.

### Administrator dashboard

`AdminDashboard.jsx` contains student/stage management, exam and question
creation, video review and Stage 3 qualification, product approval, product
request status management, prize create/edit/delete, and exam-score winners.
The Students tab shows automatic grand-finale qualification. Stage 4 cannot be
manually assigned before the qualification rule is met.

## UI states and data boundaries

Screens use loading, error, empty, and success messages for API-driven data.
Student video files remain private to the student and authorized admin users.
The public product catalogue lists approved products only; student names and
account identifiers are not exposed in product cards.

## Pending owner confirmation

- Stage 4/finale event format, date, location, and participation instructions.
- Whether the current support email is the final public support contact.
- Final branding assets and any social-media URLs.
- Any future payment provider and sales process. The current purchase-request
  workflow intentionally takes no payment.
