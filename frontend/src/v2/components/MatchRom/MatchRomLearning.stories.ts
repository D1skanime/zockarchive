import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { userEvent, within } from "storybook/test";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import MatchRomBodyList from "./MatchRomBodyList.vue";
import type { MatchSearchRom } from "./types";

function candidate(
  learningLevel: "suggestion" | "open",
  learningReasons: string[],
  summary: string,
): MatchSearchRom {
  return {
    name: "Diablo III: Reaper of Souls",
    platform_id: 1,
    is_unidentified: false,
    is_identified: true,
    launchbox_id: 720301,
    learning_level: learningLevel,
    learning_reasons: learningReasons,
    summary,
  };
}

function learningStory(result: MatchSearchRom) {
  return () => ({
    components: { MatchRomBodyList },
    setup: () => ({ results: [result] }),
    template: `
      <div style="width:min(900px, calc(100vw - 32px)); min-height:420px">
        <MatchRomBodyList
          :rom="null"
          :results="results"
          :searching="false"
          :searched="true"
        />
      </div>
    `,
  });
}

async function openCandidate({
  canvasElement,
}: {
  canvasElement: HTMLElement;
}) {
  await userEvent.click(
    within(canvasElement).getByRole("button", {
      name: /Diablo III: Reaper of Souls/,
    }),
  );
}

const meta: Meta<typeof MatchRomBodyList> = {
  title: "Im Einsatz/Manuelle Zuordnung/Lernhinweise",
  component: MatchRomBodyList,
  parameters: compositionParameters(
    "components/MatchRom/MatchRomLearning.stories.ts",
  ),
};

export default meta;
type Story = StoryObj<typeof meta>;

export const GelernterVorschlag: Story = {
  name: "Gelernter Vorschlag mit lokalisierter Evidenz",
  render: learningStory(
    candidate(
      "suggestion",
      ["independent_confirmed_contexts", "positive_evidence_profile"],
      "Eine ähnliche Schreibweise kann manuell bestätigt werden.",
    ),
  ),
  parameters: {
    docs: {
      description: {
        story:
          "Nach Auswahl des Treffers zeigen die lokalisierten Chips die unabhängigen Bestätigungskontexte und das positive Evidenzprofil.",
      },
    },
  },
  play: openCandidate,
};

export const BestaetigungErforderlich: Story = {
  name: "Bestätigung erforderlich bei zu wenig Beispielen",
  render: learningStory(
    candidate(
      "open",
      ["insufficient_confirmed_examples"],
      "Die Zuordnung bleibt offen, bis ausreichend unabhängige Beispiele vorliegen.",
    ),
  ),
  parameters: {
    docs: {
      description: {
        story:
          "Die Zuordnung bleibt offen und verlangt eine Bestätigung, wenn die unabhängigen Beispiele nicht ausreichen.",
      },
    },
  },
  play: openCandidate,
};

export const NachWiderruf: Story = {
  name: "Nach Widerruf bleibt die Zuordnung offen",
  render: learningStory(
    candidate(
      "open",
      ["insufficient_confirmed_examples"],
      "Nach dem Widerruf wird das entfernte Beispiel nicht weiterverwendet.",
    ),
  ),
  parameters: {
    docs: {
      description: {
        story:
          "Der offene Zustand nach einem Widerruf zeigt, dass die entzogene Bestätigung nicht als Lernbeleg erhalten bleibt.",
      },
    },
  },
  play: openCandidate,
};
