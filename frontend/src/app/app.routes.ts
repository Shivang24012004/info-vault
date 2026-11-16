import { Routes } from '@angular/router';

import { authGuard } from './core/auth/auth.guard';
import { AuthenticatedShell } from './layout/authenticated-shell/authenticated-shell';
import { TenantShell } from './layout/tenant-shell/tenant-shell';
import { ConversationChatContainer } from './pages/conversations/containers/conversation-chat.container';
import { ConversationsContainer } from './pages/conversations/containers/conversations.container';
import { CreateWorkspaceContainer } from './pages/create-workspace/containers/create-workspace.container';
import { DocumentDetailContainer } from './pages/document-detail/containers/document-detail.container';
import { DocumentsContainer } from './pages/documents/containers/documents.container';
import { PeopleContainer } from './pages/people/containers/people.container';
import { SessionExpiredContainer } from './pages/session-expired/containers/session-expired.container';
import { SignInContainer } from './pages/sign-in/containers/sign-in.container';
import { TenantContainer } from './pages/tenant/containers/tenant.container';
import { UserPermissionsContainer } from './pages/user-permissions/containers/user-permissions.container';

export const routes: Routes = [
  { path: 'create-workspace', component: CreateWorkspaceContainer },
  { path: 'session-expired', component: SessionExpiredContainer },
  { path: 'tenant/:tenantId', component: TenantContainer },
  {
    path: 't/:tenantId',
    component: TenantShell,
    children: [
      { path: 'sign-in', component: SignInContainer },
      {
        path: '',
        component: AuthenticatedShell,
        canActivate: [authGuard],
        children: [
          { path: 'conversations', component: ConversationsContainer },
          {
            path: 'conversations/:conversationId',
            component: ConversationChatContainer,
          },
          { path: 'documents', component: DocumentsContainer },
          { path: 'documents/:documentId', component: DocumentDetailContainer },
          { path: 'people', component: PeopleContainer },
          { path: 'user-permissions', component: UserPermissionsContainer },
          { path: '', redirectTo: 'documents', pathMatch: 'full' },
        ],
      },
    ],
  },
  { path: '', redirectTo: 'create-workspace', pathMatch: 'full' },
  { path: '**', redirectTo: 'create-workspace' },
];
