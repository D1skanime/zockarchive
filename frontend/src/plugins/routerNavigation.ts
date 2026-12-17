import { storeToRefs } from "pinia";
import type { Router } from "vue-router";
import i18n from "@/locales";
import { startViewTransition } from "@/plugins/transition";
import storeAuth from "@/stores/auth";
import storeHeartbeat from "@/stores/heartbeat";
import type { User } from "@/stores/users";
import { resolveSetupRoute } from "@/v2/composables/useSetupRouteGuard";
import { PROJECT_NAME } from "@/v2/config/project";
import { ROUTES } from "./routerIdentity";

interface RoutePermissions {
  path: string;
  requiredScopes: string[];
}

const routePermissions: RoutePermissions[] = [
  { path: ROUTES.CLIENT_API_TOKENS, requiredScopes: ["me.write"] },
  { path: ROUTES.SCAN, requiredScopes: ["platforms.write"] },
  { path: ROUTES.UPLOAD, requiredScopes: ["roms.write"] },
  { path: ROUTES.LIBRARY_MANAGEMENT, requiredScopes: ["platforms.write"] },
  { path: ROUTES.SCAN_SETTINGS, requiredScopes: ["platforms.write"] },
  { path: ROUTES.ADMINISTRATION, requiredScopes: ["users.write"] },
  { path: ROUTES.LOGS, requiredScopes: ["logs.read"] },
];

const authExemptRoutes = [
  ROUTES.LOGIN,
  ROUTES.SETUP,
  ROUTES.PASSWORD_RESET,
  ROUTES.REGISTER,
  ROUTES.PAIR,
] as const;

type AuthExemptRoute = (typeof authExemptRoutes)[number];

export function isAuthExemptRoute(route: string): route is AuthExemptRoute {
  return (authExemptRoutes as readonly string[]).includes(route);
}

function checkRoutePermissions(route: string, user: User | null): boolean {
  if (isAuthExemptRoute(route)) return true;
  if (!user) return false;
  const routeConfig = routePermissions.find((config) => config.path === route);
  return (
    !routeConfig ||
    routeConfig.requiredScopes.every((scope) =>
      user.oauth_scopes.includes(scope),
    )
  );
}

export function installNavigationGuards(router: Router) {
  router.beforeEach(async (to, _from, next) => {
    const heartbeat = storeHeartbeat();
    const auth = storeAuth();
    const { user } = storeToRefs(auth);
    const currentRoute = to.name?.toString();
    try {
      if (!heartbeat.connected) {
        document.title = to.meta.title
          ? i18n.global.t(to.meta.title as string)
          : PROJECT_NAME;
        return next();
      }
      const setupRedirect = await resolveSetupRoute({
        route: currentRoute,
        fullPath: to.fullPath,
        connected: heartbeat.connected,
        showWizard: heartbeat.value.SYSTEM.SHOW_SETUP_WIZARD,
        user: user.value,
      });
      if (setupRedirect) return next(setupRedirect);
      if (!user.value && (!currentRoute || !isAuthExemptRoute(currentRoute))) {
        return next({
          name: ROUTES.LOGIN,
          query: { next: to.query.next ?? to.fullPath },
        });
      }
      if (currentRoute && !checkRoutePermissions(currentRoute, user.value)) {
        return next({ name: ROUTES.NOT_FOUND });
      }
      if (
        currentRoute === ROUTES.LOGS &&
        heartbeat.value.FRONTEND.DISABLE_LOGS_VIEWER
      ) {
        return next({ name: ROUTES.NOT_FOUND });
      }
      document.title = to.meta.title
        ? i18n.global.t(to.meta.title as string)
        : PROJECT_NAME;
      next();
    } catch (error) {
      console.error("Navigation guard error:", error);
      document.title = PROJECT_NAME;
      next({ name: ROUTES.LOGIN });
    }
  });
  router.beforeResolve(async (to, from) => {
    if (to.path === from.path) return;
    const viewTransition = startViewTransition();
    await viewTransition.captured;
  });
}
