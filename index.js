import pkg from '@slack/bolt';
const { App } = pkg;
import { WebClient } from '@slack/web-api';
import {ChatOpenAI} from './langchain.js';
import { ChatPromptTemplate } from 'langchain/prompts';
import express from 'express';
import dotenv from 'dotenv';
import axios from 'axios';
import { prepareStepArgs } from '@slack/bolt/dist/WorkflowStep';

dotenv.config();

const log = {
    info: (msg, ...args) => console.log( `[INFO] ${msg}`, ...args),
    error: (msg, ...args) => console.error( `[ERROR] ${msg}`, ...args),
    debug: (msg, ...args) => process.env.NODE_ENV === 'development' && console.debug( `[DEBUG] ${msg}`, ...args)
};

class Jarvis{
    constructor() {
        this.app = express()
        this.slackApp = new App({
            token: process.env.SLACK_BOT_TOKEN,
            signingSecret: process.env.SLACK_SIGNING_SECRET,
            SocketMode: true,
        });
        this.webClient = new WebClient(process.env.SLACK_BOT_TOKEN);
        this.apenai = newChatOpenAI({
            modelName: 'gpt-4',
            temperature: 0.3,
            apiKey: process.env.OPENAI_API_KEY,
        });

        this.setupSlackEvents();
        this.setupExpress();

        this.setupSlackEvents();
    }

    setupSlackEvents() {
        this.slackApp.event('team_join', async ({ event }) => {
            try {
                    log.info(`New user joined: ${event.user.real_name 
                        || event.user.name}`)
                    const userInfo = await this.getUserInfo(event.user.id);
                    await this.analyzeAndPostMember(userInfo);
                } catch (error) {
                    log.error('Error handling team_join event:', error.message);
                }
            });
        }
        this.slack.event('member_joined_channel', async ({ event }) => {
            try{
                if (event.channel_type === 'C') {
                    log.info(`User ${event.user} joined channel ${event.channel}`);
                    const userInfo = await this.getUserInfo(event.user);
                    await this.analyzeAndPostMember(userInfo);
                }

            } catch (error) {
                log.error('Error handling member_joined_channel event:', error.message);
            }
        });
        this.slack.error(async (error) => { log.error('Slack error:', error.message); });
    }
    setupExpress() {
        this.app.use(express.json());
        
        this.app.get('/health', (req, res) => {
            res.json({ status: 'healthy', timestamp: new Date().toISOString() });

            if (process.env.NODE_ENV === 'development') {
                this.app.post('/test/analyze-member', async (req, res) => {
                    try {
                        const memberInfo = req.body;
                        if memberInfo)
                    }catch (error) {
                        log.error('Error in test/analyze-member:', error.message);
                        res.status(500).json({ error: 'Analysis failed', message: error.message });
                    }
        });
    }
}   