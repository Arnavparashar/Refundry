import { Link, type RouteObject } from "react-router";
import { MessagePage } from "@/components/MessagePage";
import { LoginPage } from "@/features/auth/LoginPage";
import { RequireSession } from "@/features/auth/RequireSession";
import { CaseDetailPage } from "@/features/cases/CaseDetailPage";
import { CaseListPage } from "@/features/cases/CaseListPage";
import { NewCasePage } from "@/features/cases/NewCasePage";
import { LandingPage } from "@/features/landing/LandingPage";
import { CrashPage } from "./CrashPage";
import { Layout } from "./Layout";

export const routes: RouteObject[] = [
  {
    errorElement: <CrashPage />,
    children: [
      { path: "/", element: <LandingPage /> },
      { path: "/login", element: <LoginPage /> },
      {
        element: <RequireSession />,
        children: [
          {
            element: <Layout />,
            children: [
              { path: "/cases", element: <CaseListPage /> },
              { path: "/cases/new", element: <NewCasePage /> },
              { path: "/cases/:caseId", element: <CaseDetailPage /> },
              { path: "*", element: <UnknownPage /> },
            ],
          },
        ],
      },
    ],
  },
];

function UnknownPage() {
  return (
    <MessagePage title="Page not found">
      <p>Nothing is at this address. The link may be old or mistyped.</p>
      <p>
        <Link to="/cases" className="link">
          Go to all cases
        </Link>
      </p>
    </MessagePage>
  );
}
