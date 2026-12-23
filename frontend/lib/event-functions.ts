export type EventFunction = {
  id: string;
  name: string;
  function_type: string;
  event_date: string | null;
  starts_at: string | null;
  ends_at: string | null;
  venue: string | null;
  position: number;
};

export function formatFunctionTime(value: string) {
  return new Intl.DateTimeFormat("en-UG", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Africa/Kampala",
  }).format(new Date(value));
}
