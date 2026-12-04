import { TutorChat } from "./screens/TutorChat";
import { httpApi } from "./api";

const api = httpApi();

export function App() {
  return <TutorChat api={api} />;
}
