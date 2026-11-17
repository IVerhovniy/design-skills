// Сборка three.js в один IIFE-файл для сцен на file:// (ES-модули с file:// Chromium не грузит).
import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
window.THREE = Object.assign({}, THREE, {GLTFLoader, RoomEnvironment});
