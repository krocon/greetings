import { Body, Controller, Get, Header, Param, Post } from '@nestjs/common';
import { parseCardInput } from './card-input.js';
import { CardsService } from './cards.service.js';

@Controller('cards')
export class CardsController {
  constructor(private readonly cards: CardsService) {}

  @Post()
  create(@Body() body: unknown) {
    return this.cards.create(parseCardInput(body));
  }

  @Get(':slug')
  @Header('Cache-Control', 'private, no-store')
  find(@Param('slug') slug: string) {
    return this.cards.find(slug);
  }
}
