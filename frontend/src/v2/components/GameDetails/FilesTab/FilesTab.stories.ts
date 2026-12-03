import type { Meta, StoryObj } from "@storybook/vue3-vite";
import type { DetailedRomSchema } from "@/__generated__";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import FilesTab from "./FilesTab.vue";

const multiDiscRom = {
  id: 57,
  full_path: "dreamcast/roms/Resident Evil - Code - Veronica",
  fs_name: "Resident Evil - Code - Veronica (Germany) (Disc1) (Track1).zip",
  fs_path: "dreamcast/roms",
  fs_size_bytes: 2_100_000_000,
  has_simple_single_file: false,
  missing_from_fs: false,
  revision: null,
  sha1_hash: null,
  md5_hash: null,
  crc_hash: null,
  ra_hash: null,
  components: [],
  files: [
    {
      id: 701,
      file_name:
        "Resident Evil - Code - Veronica (Germany) (Disc1) (Track1).zip",
      full_path:
        "dreamcast/roms/Resident Evil - Code - Veronica/Resident Evil - Code - Veronica (Germany) (Disc1) (Track1).zip",
      file_path: ".",
      file_size_bytes: 1_050_000_000,
      category: null,
      crc_hash: null,
      md5_hash: null,
      sha1_hash: null,
      chd_sha1_hash: null,
      ra_hash: null,
      track_meta: null,
    },
    {
      id: 702,
      file_name: "Resident Evil - Code - Veronica (Germany) (Disc2).zip",
      full_path:
        "dreamcast/roms/Resident Evil - Code - Veronica/Resident Evil - Code - Veronica (Germany) (Disc2).zip",
      file_path: ".",
      file_size_bytes: 1_050_000_000,
      category: null,
      crc_hash: null,
      md5_hash: null,
      sha1_hash: null,
      chd_sha1_hash: null,
      ra_hash: null,
      track_meta: null,
    },
  ],
} as unknown as DetailedRomSchema;

const singleFileRom = {
  ...multiDiscRom,
  id: 58,
  fs_name: "Last Rebellion.zip",
  fs_size_bytes: 2_830_000_000,
  has_simple_single_file: true,
  files: [
    {
      ...multiDiscRom.files[0],
      id: 703,
      file_name: "Last Rebellion.zip",
      full_path: "ps3/roms/Last Rebellion.zip",
      file_size_bytes: 2_830_000_000,
    },
  ],
} as unknown as DetailedRomSchema;

const meta: Meta<typeof FilesTab> = {
  title: "Im Einsatz/Zusammengesetzt/Dateien eines Spiels",
  component: FilesTab,
  parameters: compositionParameters(
    "components/GameDetails/FilesTab/FilesTab.stories.ts",
  ),
};

export default meta;
type Story = StoryObj<typeof FilesTab>;

export const MehrdiscDateien: Story = {
  name: "Mehrdisc-Archive einzeln auswählen",
  args: { rom: multiDiscRom },
};

export const EinzeldateiOhneDoppelzusammenfassung: Story = {
  name: "Einzeldatei ohne doppelte Zusammenfassung",
  args: { rom: singleFileRom },
};
