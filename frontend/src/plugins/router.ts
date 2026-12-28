import {
  createRouter,
  createWebHistory,
  type NavigationGuardWithThis,
  type RouteLocationGeneric,
} from "vue-router";
import i18n from "@/locales";
import romApi from "@/services/api/rom";
import storeRoms from "@/stores/roms";
import { PROJECT_NAME } from "@/v2/config/project";
import { v2Layouts, v2RouteComponents } from "@/v2/router/routes";
import { ROUTES, parseSafeRouteId } from "./routerIdentity";
import { installNavigationGuards } from "./routerNavigation";

export { ROUTES, parseSafeRouteId } from "./routerIdentity";
export { isAuthExemptRoute } from "./routerNavigation";
function v2For(routeName: string) {
  const component = v2RouteComponents[routeName];
  if (!component) throw new Error("Missing v2 route component: " + routeName);
  return component;
}
const routes = [
  {
    path: "/setup",
    component: v2Layouts.auth,
    children: [
      {
        path: "",
        name: ROUTES.SETUP,
        meta: {
          title: i18n.global.t("login.setup-wizard"),
        },
        component: v2For(ROUTES.SETUP),
      },
    ],
  },
  {
    path: "/login",
    component: v2Layouts.auth,
    children: [
      {
        path: "",
        name: ROUTES.LOGIN,
        meta: {
          title: i18n.global.t("login.login"),
        },
        component: v2For(ROUTES.LOGIN),
      },
    ],
  },
  {
    path: "/reset-password",
    component: v2Layouts.auth,
    children: [
      {
        path: "",
        name: ROUTES.PASSWORD_RESET,
        meta: {
          title: i18n.global.t("login.reset-password"),
        },
        component: v2For(ROUTES.PASSWORD_RESET),
      },
    ],
  },
  {
    path: "/register",
    component: v2Layouts.auth,
    children: [
      {
        path: "",
        name: ROUTES.REGISTER,
        meta: {
          title: i18n.global.t("login.register"),
        },
        component: v2For(ROUTES.REGISTER),
      },
    ],
  },
  {
    path: "/",
    name: ROUTES.MAIN,
    meta: {
      title: PROJECT_NAME,
    },
    component: v2Layouts.main,
    children: [
      {
        path: "",
        name: ROUTES.HOME,
        meta: {
          title: i18n.global.t("settings.home"),
        },
        component: v2For(ROUTES.HOME),
      },
      {
        path: "search",
        name: ROUTES.SEARCH,
        meta: {
          title: i18n.global.t("common.search"),
        },
        component: v2For(ROUTES.SEARCH),
      },
      {
        path: "downloads",
        name: ROUTES.DOWNLOADS,
        meta: { title: i18n.global.t("rom.game-downloads") },
        component: v2For(ROUTES.DOWNLOADS),
      },

      {
        path: "platform/:platform",
        name: ROUTES.PLATFORM,
        component: v2For(ROUTES.PLATFORM),
      },
      {
        path: "platforms/:platformId/storage",
        name: ROUTES.PLATFORM_STORAGE_MAPPING,
        meta: {
          title: i18n.global.t(
            "storage.administration",
            "Storage administration",
          ),
        },
        component: v2For(ROUTES.PLATFORM_STORAGE_MAPPING),
      },
      {
        path: "collection/:collection",
        name: ROUTES.COLLECTION,
        component: v2For(ROUTES.COLLECTION),
      },
      {
        path: "collection/virtual/:collection",
        name: ROUTES.VIRTUAL_COLLECTION,
        component: v2For(ROUTES.VIRTUAL_COLLECTION),
      },
      {
        path: "collection/smart/:collection",
        name: ROUTES.SMART_COLLECTION,
        component: v2For(ROUTES.SMART_COLLECTION),
      },
      {
        path: "rom",
        redirect: { name: ROUTES.HOME },
      },
      {
        path: "rom/:rom",
        name: ROUTES.ROM,
        component: v2For(ROUTES.ROM),
        beforeEnter: (async (to, _from, next) => {
          const romId = parseSafeRouteId(to.params.rom);
          if (romId === null) {
            next({ name: ROUTES.NOT_FOUND });
            return;
          }

          const romsStore = storeRoms();
          if (!romsStore.currentRom || romsStore.currentRom.id !== romId) {
            try {
              const data = await romApi.getRom({
                romId,
                metadataLocale: i18n.global.locale.value,
              });
              romsStore.setCurrentRom(data.data);
            } catch (error) {
              console.error(error);
              next({ name: ROUTES.NOT_FOUND });
              return;
            }
          }
          next();
        }) as NavigationGuardWithThis<undefined>,
      },
      {
        path: "rom/:rom/dlc/:component",
        name: ROUTES.PC_DLC,
        component: v2For(ROUTES.PC_DLC),
        beforeEnter: (async (to, _from, next) => {
          const romId = parseSafeRouteId(to.params.rom);
          const componentId = parseSafeRouteId(to.params.component);
          if (romId === null || componentId === null) {
            next({ name: ROUTES.NOT_FOUND });
            return;
          }

          const romsStore = storeRoms();
          if (!romsStore.currentRom || romsStore.currentRom.id !== romId) {
            try {
              const { data } = await romApi.getRom({ romId });
              romsStore.setCurrentRom(data);
            } catch (error) {
              console.error(error);
            }
          }
          next();
        }) as NavigationGuardWithThis<undefined>,
      },
      {
        path: "rom/:rom/ejs",
        name: ROUTES.EMULATORJS,
        component: v2For(ROUTES.EMULATORJS),
      },
      {
        path: "rom/:rom/ruffle",
        name: ROUTES.RUFFLE,
        component: v2For(ROUTES.RUFFLE),
      },
      {
        path: "april-fools",
        name: ROUTES.APRIL_FOOLS,
        component: v2For(ROUTES.APRIL_FOOLS),
      },
      {
        path: "rom/:rom/stream",
        name: ROUTES.STREAM,
        component: v2For(ROUTES.STREAM),
      },
      // Settings group — every settings route shares the same v2
      // sub-layout (sidebar + content panel). Library Tools (Scan /
      // Upload / Patcher) live here too so they share the settings
      // sidebar shell. v1 keeps its existing per-view structure via the
      // `passthrough` default named view.
      {
        path: "",
        name: "settings-layout",
        component: v2Layouts.settings,
        children: [
          {
            path: "scan",
            name: ROUTES.SCAN,
            meta: {
              title: i18n.global.t("scan.scan"),
              bare: true,
            },
            component: v2For(ROUTES.SCAN),
          },
          {
            path: "intelligence",
            name: ROUTES.INTELLIGENCE,
            meta: { title: i18n.global.t("intelligence.title"), bare: true },
            component: v2For(ROUTES.INTELLIGENCE),
          },
          {
            path: "upload",
            name: ROUTES.UPLOAD,
            meta: {
              title: i18n.global.t("common.upload-roms", "Upload ROMs"),
            },
            component: v2For(ROUTES.UPLOAD),
          },
          {
            path: "activity",
            name: ROUTES.ACTIVITY,
            meta: {
              title: i18n.global.t("activity.active-sessions"),
              bare: true,
            },
            component: v2For(ROUTES.ACTIVITY),
          },
          {
            path: "user/:user",
            name: ROUTES.USER_PROFILE,
            meta: { bare: true },
            component: v2For(ROUTES.USER_PROFILE),
          },
          {
            path: "user-interface",
            name: ROUTES.USER_INTERFACE,
            meta: {
              title: i18n.global.t("common.user-interface"),
              bare: true,
            },
            component: v2For(ROUTES.USER_INTERFACE),
          },
          {
            path: "library-management",
            name: ROUTES.LIBRARY_MANAGEMENT,
            meta: {
              title: i18n.global.t("common.library-management"),
              bare: true,
            },
            component: v2For(ROUTES.LIBRARY_MANAGEMENT),
          },
          {
            path: "scan-settings",
            name: ROUTES.SCAN_SETTINGS,
            meta: {
              title: i18n.global.t("settings.scan-settings"),
              bare: true,
            },
            component: v2For(ROUTES.SCAN_SETTINGS),
          },
          {
            path: "metadata-sources",
            name: ROUTES.METADATA_SOURCES,
            meta: {
              title: i18n.global.t("scan.metadata-sources"),
              bare: true,
            },
            component: v2For(ROUTES.METADATA_SOURCES),
          },
          {
            path: "client-api-tokens",
            name: ROUTES.CLIENT_API_TOKENS,
            meta: {
              title: i18n.global.t("settings.client-api-tokens"),
              bare: true,
            },
            component: v2For(ROUTES.CLIENT_API_TOKENS),
          },
          {
            path: "administration",
            name: ROUTES.ADMINISTRATION,
            meta: {
              title: i18n.global.t("common.administration"),
              bare: true,
            },
            component: v2For(ROUTES.ADMINISTRATION),
          },
          {
            path: "server-stats",
            name: ROUTES.SERVER_STATS,
            meta: {
              title: i18n.global.t("common.server-stats"),
              bare: true,
            },
            component: v2For(ROUTES.SERVER_STATS),
          },
          {
            path: "logs",
            name: ROUTES.LOGS,
            meta: {
              title: i18n.global.t("common.logs"),
              bare: true,
              // The log panel fills the viewport and scrolls internally
              // instead of growing the document — see SettingsLayout `fill`.
              fill: true,
            },
            component: v2For(ROUTES.LOGS),
          },
          {
            // Controller-debug lives outside the Settings sidebar
            // but reuses the same chrome (sidebar layout + bare
            // body) so the input system inspector reads as another
            // settings-adjacent tool rather than a standalone view.
            path: "controller-debug",
            name: ROUTES.CONTROLLER_DEBUG,
            meta: { title: "Controller debug", bare: true },
            component: v2For(ROUTES.CONTROLLER_DEBUG),
          },
        ],
      },
      {
        // V2-only index of platforms. V1 uses its drawer for navigation so
        // it redirects this URL home; v2 renders PlatformsIndex.vue.
        path: "platforms",
        name: ROUTES.PLATFORMS_INDEX,
        meta: { title: i18n.global.t("common.platforms") },
        component: v2For(ROUTES.PLATFORMS_INDEX),
      },
      {
        path: "collections",
        name: ROUTES.COLLECTIONS_INDEX,
        meta: { title: i18n.global.t("common.collections") },
        component: v2For(ROUTES.COLLECTIONS_INDEX),
      },
      {
        path: ":pathMatch(.*)*",
        name: ROUTES.NOT_FOUND,
        component: v2For(ROUTES.NOT_FOUND),
      },
    ],
  },
  {
    path: "/pair/device",
    name: ROUTES.PAIR_DEVICE,
    component: () => import("@/v2/views/DevicePairShell.vue"),
  },
  {
    path: "/pair",
    name: ROUTES.PAIR,
    component: () => import("@/v2/views/PairDispatcher.vue"),
  },
  // Old console links retain their destination through explicit v2 redirects.
  {
    path: "/console",
    redirect: { name: ROUTES.HOME },
    children: [
      {
        path: "",
        name: ROUTES.CONSOLE_HOME,
        redirect: { name: ROUTES.HOME },
      },
      {
        path: "platform/:id",
        name: ROUTES.CONSOLE_PLATFORM,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.PLATFORM,
          params: { platform: to.params.id },
        }),
      },
      {
        path: "collection/:id",
        name: ROUTES.CONSOLE_COLLECTION,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.COLLECTION,
          params: { collection: to.params.id },
        }),
      },
      {
        path: "collection/smart/:id",
        name: ROUTES.CONSOLE_SMART_COLLECTION,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.SMART_COLLECTION,
          params: { collection: to.params.id },
        }),
      },
      {
        path: "collection/virtual/:id",
        name: ROUTES.CONSOLE_VIRTUAL_COLLECTION,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.VIRTUAL_COLLECTION,
          params: { collection: to.params.id },
        }),
      },
      {
        path: "rom/:rom",
        name: ROUTES.CONSOLE_ROM,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.ROM,
          params: to.params,
        }),
      },
      {
        path: "rom/:rom/play",
        name: ROUTES.CONSOLE_PLAY,
        redirect: (to: RouteLocationGeneric) => ({
          name: ROUTES.EMULATORJS,
          params: to.params,
        }),
      },
    ],
  },
];
const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition;
    if (to.path === from.path) return false;
    return { left: 0, top: 0 };
  },
});
installNavigationGuards(router);
export default router;
