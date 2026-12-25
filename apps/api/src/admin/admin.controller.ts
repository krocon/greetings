import {
  Body,
  Controller,
  Delete,
  Get,
  Header,
  HttpCode,
  HttpException,
  HttpStatus,
  Param,
  Post,
  Query,
  Res,
  UnauthorizedException,
  UseGuards,
} from '@nestjs/common';
import { AdminAuth, sessionCookie } from './admin-auth.js';
import { AdminCardsService } from './admin-cards.service.js';
import { parseCardId, parseListQuery } from './admin-query.js';
import { AdminRequestGuard, AdminSessionGuard } from './admin.guard.js';

interface CookieTarget {
  setHeader(name: string, value: string): unknown;
}

/** Hinter HTTPS darf das Cookie nur verschlüsselt reisen, lokal läuft alles über HTTP. */
const secure = () => process.env.PUBLIC_BASE_URL?.startsWith('https://') ?? false;

@Controller('admin/session')
@UseGuards(AdminRequestGuard)
export class AdminSessionController {
  constructor(private readonly auth: AdminAuth) {}

  @Post()
  @HttpCode(HttpStatus.NO_CONTENT)
  login(@Body() body: unknown, @Res({ passthrough: true }) response: CookieTarget) {
    const result = this.auth.login((body as { password?: unknown } | null)?.password);
    if (result.status !== 'ok') {
      throw result.status === 'locked'
        ? new HttpException(
            'Zu viele Fehlversuche. Versuche es in ein paar Minuten noch einmal.',
            HttpStatus.TOO_MANY_REQUESTS,
          )
        : new UnauthorizedException('Das Passwort stimmt nicht.');
    }
    response.setHeader('Set-Cookie', sessionCookie(result.token, secure()));
  }

  @Delete()
  @HttpCode(HttpStatus.NO_CONTENT)
  logout(@Res({ passthrough: true }) response: CookieTarget) {
    response.setHeader('Set-Cookie', sessionCookie(null, secure()));
  }
}

/** Jede Route dieser Klasse verlangt eine Anmeldung, auch später ergänzte. */
@Controller('admin/cards')
@UseGuards(AdminSessionGuard)
export class AdminCardsController {
  constructor(private readonly cards: AdminCardsService) {}

  @Get()
  @Header('Cache-Control', 'private, no-store')
  list(@Query() query: Record<string, unknown>) {
    return this.cards.list(parseListQuery(query));
  }

  @Delete(':id')
  @HttpCode(HttpStatus.NO_CONTENT)
  remove(@Param('id') id: string) {
    return this.cards.remove(parseCardId(id));
  }
}
