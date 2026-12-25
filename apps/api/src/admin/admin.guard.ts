import {
  type CanActivate,
  type ExecutionContext,
  ForbiddenException,
  Injectable,
  ServiceUnavailableException,
  UnauthorizedException,
} from '@nestjs/common';
import { AdminAuth, MIN_PASSWORD_LENGTH } from './admin-auth.js';

function enforce(auth: AdminAuth, context: ExecutionContext, needsSession: boolean): true {
  const request = context.switchToHttp().getRequest<{
    headers: Record<string, string | string[] | undefined>;
  }>();
  switch (auth.check(request.headers, needsSession)) {
    case 'ok':
      return true;
    case 'unconfigured':
      throw new ServiceUnavailableException(
        `Der Admin-Bereich ist nicht eingerichtet. Trage ADMIN_PASSWORD mit mindestens ` +
          `${MIN_PASSWORD_LENGTH} Zeichen in die .env ein und starte die API neu.`,
      );
    case 'foreign':
      throw new ForbiddenException('Diese Anfrage kommt nicht von der Admin-Seite.');
    case 'anonymous':
      throw new UnauthorizedException('Bitte melde dich an.');
  }
}

/** Für An- und Abmeldung: Admin-Bereich eingerichtet und Anfrage von der eigenen Seite. */
@Injectable()
export class AdminRequestGuard implements CanActivate {
  constructor(private readonly auth: AdminAuth) {}

  canActivate(context: ExecutionContext) {
    return enforce(this.auth, context, false);
  }
}

/** Für alles andere: zusätzlich eine gültige Anmeldung. */
@Injectable()
export class AdminSessionGuard implements CanActivate {
  constructor(private readonly auth: AdminAuth) {}

  canActivate(context: ExecutionContext) {
    return enforce(this.auth, context, true);
  }
}
