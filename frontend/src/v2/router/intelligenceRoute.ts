import i18n from "@/locales";
import { ROUTES } from "@/plugins/routerIdentity";
import { v2For } from "@/v2/router/routes";

export const intelligenceRoute = {
  path: "intelligence",
  name: ROUTES.INTELLIGENCE,
  meta: { title: i18n.global.t("intelligence.title"), bare: true },
  component: v2For(ROUTES.INTELLIGENCE),
};

export const communityManagementRoute = {
  path: "community-management",
  name: ROUTES.COMMUNITY_MANAGEMENT,
  meta: { title: i18n.global.t("community.title"), bare: true },
  component: v2For(ROUTES.COMMUNITY_MANAGEMENT),
};
